/**
 * SheetHub extension — background service worker.
 *
 * MV3 service workers get killed aggressively, so all network work happens
 * inside message handlers (which keeps the worker alive as long as the
 * returned promise is pending).
 */

import { api, processTables, download, getToken, getPrefs, clearSession } from "../lib/api.js";

const ALARM_NAME = "sheethub_session_watchdog";

/**
 * Describe an unexpected file shape so failures are diagnosable from the
 * popup instead of just saying "something went wrong".
 */
function describeFile(file) {
  if (!file) return "no file";
  const keys = Object.keys(file).slice(0, 12).join(",");
  return `keys=[${keys}] isBlob=${file instanceof Blob} ctor=${file.constructor && file.constructor.name}`;
}

chrome.runtime.onInstalled.addListener(async (details) => {
  if (details.reason === "install") {
    await chrome.tabs.create({ url: chrome.runtime.getURL("src/popup/popup.html?welcome=1") });
  }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    try {
      switch (message?.type) {
        case "SH_AUTH_STATE": {
          const token = await getToken();
          if (!token) return sendResponse({ authenticated: false });
          try {
            const me = await api.me();
            return sendResponse({ authenticated: true, user: me.user || me });
          } catch (e) {
            if (e.code === "unauthorized") return sendResponse({ authenticated: false });
            throw e;
          }
        }

        case "SH_PROCESS_TABLES": {
          if (!(await getToken())) {
            return sendResponse({ ok: false, code: "unauthorized", error: "Sign in first." });
          }
          const data = await processTables(message.jobId, message.tableIndices);
          return sendResponse({ ok: true, ...data });
        }

        case "SH_DOWNLOAD": {
          const blob = await download(message.downloadId, message.format || "xlsx");
          const name = message.filename || `sheethub.${message.format || "xlsx"}`;
          const url = URL.createObjectURL(blob);
          await chrome.downloads.download({ url, filename: name, saveAs: true });
          // Revoke after a delay — Chrome needs the URL to still be alive
          // when it picks the download up.
          setTimeout(() => URL.revokeObjectURL(url), 60000);
          return sendResponse({ ok: true });
        }

        case "SH_PING":
          return sendResponse({ ok: true, prefs: await getPrefs() });

        default:
          return sendResponse({ ok: false, error: `Unknown message: ${message?.type}` });
      }
    } catch (e) {
      return sendResponse({
        ok: false,
        code: e.code || "error",
        error: e.message || String(e),
      });
    }
  })();

  // Keep the message channel open for the async response.
  return true;
});

chrome.action.onClicked.addListener(async () => {
  await chrome.tabs.create({ url: "https://pdfsheetly.vip/bank-statement-to-excel" });
});

// Periodic cleanup: drop a cached session that the server has rejected,
// so a stale token cannot wedge the popup.
//
// The `alarms` permission is declared in the manifest.  Guard anyway —
// a missing permission makes chrome.alarms undefined, and an unguarded
// call here would throw during worker startup and prevent registration.
if (chrome.alarms && chrome.alarms.create) {
  chrome.alarms.create(ALARM_NAME, { periodInMinutes: 30 });

  chrome.alarms.onAlarm.addListener(async (alarm) => {
    if (alarm.name !== ALARM_NAME) return;
    if (!(await getToken())) return;
    try {
      await api.me();
    } catch (e) {
      if (e.code === "unauthorized") await clearSession();
    }
  });
}
