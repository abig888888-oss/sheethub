/**
 * SheetHub extension — popup controller.
 *
 * Flow: pick PDF → detect tables → pick tables → extract → preview → download.
 *
 * The popup is torn down the moment the user clicks away, so all state
 * that must survive lives in the background worker or in chrome.storage.
 * Here we only keep ephemeral view state.
 */

import { api, detectTables as detectTablesApi, getToken, getEmail, setSession, clearSession, getPrefs, setPrefs } from "../lib/api.js";

const $ = (id) => document.getElementById(id);

// ── Local view state (lost when popup closes — acceptable) ──
const state = {
  file: null,
  jobId: null,
  tables: [],
  selected: new Set(),
  result: null,
};

// ── Element refs ──
const els = {
  viewAuth: $("view-auth"),
  viewMain: $("view-main"),
  email: $("email"),
  password: $("password"),
  authError: $("auth-error"),
  btnSignin: $("btn-signin"),
  btnRegister: $("btn-register"),
  dropzone: $("dropzone"),
  fileInput: $("file-input"),
  fileCard: $("file-card"),
  fileName: $("file-name"),
  fileMeta: $("file-meta"),
  btnClear: $("btn-clear"),
  step2: $("step-2"),
  step3: $("step-3"),
  tableList: $("table-list"),
  tableCount: $("table-count"),
  btnSelectAll: $("btn-select-all"),
  btnSelectNone: $("btn-select-none"),
  btnExtract: $("btn-extract"),
  balanceBanner: $("balance-banner"),
  previewTable: $("preview-table"),
  btnXlsx: $("btn-xlsx"),
  btnCsv: $("btn-csv"),
  btnOpenWeb: $("btn-open-web"),
  status: $("status"),
  statusText: $("status-text"),
  mainError: $("main-error"),
  accountEmail: $("account-email"),
  btnSignout: $("btn-signout"),
  quotaBadge: $("quota-badge"),
  settings: $("settings"),
  btnSettings: $("btn-settings"),
  btnCloseSettings: $("btn-close-settings"),
  btnSaveSettings: $("btn-save-settings"),
  modeSelect: $("mode-select"),
  apiBase: $("api-base"),
};

// ── Helpers ──────────────────────────────────────────────

function showError(el, message) {
  if (!message) {
    el.textContent = "";
    el.hidden = true;
    return;
  }
  el.textContent = message;
  el.hidden = false;
}

function setStatus(text) {
  if (text) {
    els.statusText.textContent = text;
    els.status.hidden = false;
  } else {
    els.status.hidden = true;
  }
}

function setBusy(busy) {
  els.btnSignin.disabled = busy;
  els.btnRegister.disabled = busy;
  els.btnXlsx.disabled = busy;
  els.btnCsv.disabled = busy;
}

function formatBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

function fileBaseName(name) {
  return name.replace(/\.pdf$/i, "");
}

/**
 * Send a message to the background worker and unwrap the response.
 *
 * `type` is the message discriminator — it must not be overridable by
 * payload fields, so it is set last.
 */
async function bg(type, payload = {}) {
  const res = await chrome.runtime.sendMessage({ ...payload, type });
  if (!res) throw new Error("No response from background worker.");
  if (!res.ok && res.code) {
    const err = new Error(res.error || "Request failed");
    err.code = res.code;
    throw err;
  }
  return res;
}

// ── Auth view ────────────────────────────────────────────

async function doAuth(kind) {
  const email = els.email.value.trim();
  const password = els.password.value;
  showError(els.authError, "");

  if (!email || !password) {
    showError(els.authError, "Enter your email and password.");
    return;
  }

  setBusy(true);
  try {
    const res = kind === "login" ? await api.login(email, password) : await api.register(email, password);
    await setSession(res.token, res.user?.email || email);
    await enterApp();
  } catch (e) {
    showError(els.authError, e.message || "Something went wrong.");
  } finally {
    setBusy(false);
  }
}

// ── Main view ────────────────────────────────────────────

async function enterApp() {
  const email = await getEmail();
  els.accountEmail.textContent = email || "";
  els.viewAuth.hidden = true;
  els.viewMain.hidden = false;

  await refreshQuota();
}

async function refreshQuota() {
  try {
    const q = await api.quota();
    // The backend returns `pages_left` (not `remaining`).
    if (q && typeof q.pages_left === "number") {
      els.quotaBadge.hidden = false;
      els.quotaBadge.textContent =
        q.pages_left >= 9999 ? "Unlimited" : `${q.pages_left} page${q.pages_left === 1 ? "" : "s"} left`;
    }
  } catch {
    // Quota is informational only — a failure here must not block the flow.
  }
}

function resetToStep1() {
  state.file = null;
  state.jobId = null;
  state.tables = [];
  state.selected.clear();
  state.result = null;

  els.fileCard.hidden = true;
  els.dropzone.hidden = false;
  els.step2.hidden = true;
  els.step3.hidden = true;
  els.balanceBanner.hidden = true;
  els.previewTable.innerHTML = "";
  els.fileInput.value = "";
  showError(els.mainError, "");
}

async function handleFile(file) {
  if (!file) return;
  if (file.type !== "application/pdf" && !/\.pdf$/i.test(file.name)) {
    showError(els.mainError, "That doesn't look like a PDF.");
    return;
  }
  if (file.size > 50 * 1024 * 1024) {
    showError(els.mainError, "File is larger than 50MB.");
    return;
  }

  showError(els.mainError, "");
  state.file = file;

  els.dropzone.hidden = true;
  els.fileCard.hidden = false;
  els.fileName.textContent = file.name;
  els.fileMeta.textContent = formatBytes(file.size);

  await detectTables();
}

async function detectTables() {
  setStatus("Uploading and detecting tables…");
  setBusy(true);
  try {
    // The upload happens HERE, in the popup page — not in the worker.
    // chrome.runtime.sendMessage serialises as JSON, which cannot carry
    // binary: a File sent to the worker arrives as an empty object.
    // The popup has direct DOM access to the File, so it uploads itself.
    const res = await detectTablesApi(state.file);
    state.jobId = res.job_id || res.jobId;
    state.tables = res.tables || [];

    if (!state.tables.length) {
      showError(els.mainError, "No tables found in this PDF. It may be a scanned image.");
      setStatus("");
      return;
    }

    // Default: select every table — most statements have one table and
    // over-selecting is easy to undo, while under-selecting is confusing.
    state.selected = new Set(state.tables.map((_, i) => i));
    renderTableList();
    els.step2.hidden = false;
    els.step3.hidden = true;
    setStatus("");
  } catch (e) {
    handleFlowError(e);
  } finally {
    setBusy(false);
  }
}

/**
 * The backend identifies a table by the (page_number, table_index) PAIR,
 * not by its position in the tables array — so we must map our selection
 * index back to that pair.
 */
function selectedPairs() {
  return [...state.selected]
    .sort((a, b) => a - b)
    .map((i) => {
      const t = state.tables[i] || {};
      return [t.page_number ?? 0, t.table_index ?? 0];
    });
}

function renderTableList() {
  els.tableList.innerHTML = "";
  els.tableCount.textContent = `${state.tables.length} found`;

  state.tables.forEach((t, i) => {
    const item = document.createElement("label");
    item.className = "table-item";

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = state.selected.has(i);
    cb.addEventListener("change", () => {
      if (cb.checked) state.selected.add(i);
      else state.selected.delete(i);
    });

    const info = document.createElement("div");
    info.className = "table-item-label";

    const title = document.createElement("div");
    title.className = "table-item-title";
    title.textContent = `Table ${i + 1}`;

    const sub = document.createElement("div");
    sub.className = "table-item-sub";
    // Backend field names: page_number / rows / cols.
    const rows = t.rows ?? t.row_count ?? "?";
    const cols = t.cols ?? t.col_count ?? t.columns ?? "?";
    const page = t.page_number ?? t.page ?? "?";
    sub.textContent = `Page ${page} · ${rows} rows × ${cols} cols`;

    info.append(title, sub);
    item.append(cb, info);
    els.tableList.appendChild(item);
  });
}

async function runExtraction() {
  if (!state.selected.size) {
    showError(els.mainError, "Select at least one table.");
    return;
  }

  showError(els.mainError, "");
  setStatus("Extracting and verifying…");
  setBusy(true);

  try {
    const pairs = selectedPairs();
    const res = await bg("SH_PROCESS_TABLES", { jobId: state.jobId, tableIndices: pairs });

    state.result = res;
    els.step2.hidden = true;
    els.step3.hidden = false;

    renderBalance(res);
    renderPreview(res);
    await refreshQuota();
    setStatus("");
  } catch (e) {
    handleFlowError(e);
  } finally {
    setBusy(false);
  }
}

function renderBalance(res) {
  const bc = res.balance_check || res.balanceCheck;
  if (!bc) {
    els.balanceBanner.hidden = true;
    return;
  }

  // BalanceCheck.to_dict() gives:
  //   status: "verified" | "mismatch" | "unavailable"
  //   verified: bool, message: str, transaction_count: int,
  //   opening_balance / closing_balance / expected_closing / difference
  const status = bc.status || "unavailable";
  const rows = bc.transaction_count ?? 0;
  const expected = bc.expected_closing ?? bc.closing_balance;
  const actual = bc.closing_balance;

  let cls = "balance-warn";
  let title = "Balance not verified";
  let body = "";

  if (status === "verified" || bc.verified === true) {
    cls = "balance-ok";
    title = "Balance verified";
    body =
      bc.message ||
      `Opening + credits − debits matches the statement's closing balance${rows ? ` across ${rows} rows` : ""}.`;
  } else if (status === "mismatch") {
    cls = "balance-bad";
    title = "Balance mismatch";
    body =
      bc.message ||
      "The statement's closing balance does not match the transactions we extracted. Please verify the output.";
  } else {
    body = bc.message || "We could not find opening/closing balance rows to check against.";
  }

  if (expected != null && actual != null && expected !== actual) {
    body += ` Expected ${expected}, got ${actual}.`;
  }

  els.balanceBanner.className = `balance-banner ${cls}`;
  els.balanceBanner.innerHTML = "";

  const icon = document.createElement("span");
  icon.className = "bb-icon";
  icon.innerHTML =
    cls === "balance-ok"
      ? '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>'
      : cls === "balance-bad"
      ? '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>'
      : '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>';

  const text = document.createElement("div");
  const strong = document.createElement("strong");
  strong.textContent = title;
  text.append(strong, document.createTextNode(body));

  els.balanceBanner.append(icon, text);
  els.balanceBanner.hidden = false;
}

function renderPreview(res) {
  els.previewTable.innerHTML = "";

  // The backend returns `preview` as an array of row-arrays:
  //   [[date, description, amount, direction, flags], ...]
  // There is no header row in it, so we synthesise one.
  const preview = res.preview;
  if (!Array.isArray(preview) || !preview.length) {
    return;
  }

  const HEADERS = ["Date", "Description", "Amount", "Direction", "Flags"];

  const thead = document.createElement("thead");
  const hr = document.createElement("tr");
  HEADERS.forEach((h) => {
    const th = document.createElement("th");
    th.textContent = h;
    hr.appendChild(th);
  });
  thead.appendChild(hr);

  const tbody = document.createElement("tbody");
  preview.slice(0, 12).forEach((row) => {
    const tr = document.createElement("tr");
    (Array.isArray(row) ? row : []).forEach((c) => {
      const td = document.createElement("td");
      td.textContent = String(c ?? "");
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });

  els.previewTable.append(thead, tbody);
}

async function doDownload(format) {
  if (!state.result) return;
  // The file is served under `download_id` (short 8-char id), not `result_id`
  // (the shareable web-app id).
  const downloadId = state.result.download_id || state.result.downloadId;
  if (!downloadId) {
    showError(els.mainError, "Nothing to download.");
    return;
  }

  setBusy(true);
  try {
    const base = fileBaseName(state.file?.name || "statement");
    await bg("SH_DOWNLOAD", {
      downloadId,
      format,
      filename: `${base}.${format}`,
    });
  } catch (e) {
    handleFlowError(e);
  } finally {
    setBusy(false);
  }
}

function handleFlowError(e) {
  setStatus("");
  if (e.code === "unauthorized") {
    clearSession();
    showError(els.mainError, "Your session expired. Please sign in again.");
    els.viewMain.hidden = true;
    els.viewAuth.hidden = false;
    return;
  }
  showError(els.mainError, e.message || "Something went wrong.");
}

// ── Settings ─────────────────────────────────────────────

async function openSettings() {
  const prefs = await getPrefs();
  els.modeSelect.value = prefs.mode;

  const { sheethub_api_base: apiBase } = await chrome.storage.local.get(["sheethub_api_base"]);
  els.apiBase.value = apiBase || "";

  els.settings.hidden = false;
}

async function saveSettings() {
  await setPrefs({ mode: els.modeSelect.value });

  const value = els.apiBase.value.trim();
  if (value) {
    await chrome.storage.local.set({ sheethub_api_base: value.replace(/\/+$/, "") });
  } else {
    await chrome.storage.local.remove(["sheethub_api_base"]);
  }

  els.settings.hidden = true;
}

// ── Event wiring ─────────────────────────────────────────

els.btnSignin.addEventListener("click", () => doAuth("login"));
els.btnRegister.addEventListener("click", () => doAuth("register"));
els.password.addEventListener("keydown", (e) => {
  if (e.key === "Enter") doAuth("login");
});

els.dropzone.addEventListener("click", () => els.fileInput.click());
els.dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    els.fileInput.click();
  }
});

els.fileInput.addEventListener("change", (e) => handleFile(e.target.files[0]));

["dragenter", "dragover"].forEach((evt) =>
  els.dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    els.dropzone.classList.add("dragging");
  })
);
["dragleave", "drop"].forEach((evt) =>
  els.dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    els.dropzone.classList.remove("dragging");
  })
);
els.dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer?.files?.[0];
  handleFile(file);
});

els.btnClear.addEventListener("click", resetToStep1);

els.btnSelectAll.addEventListener("click", () => {
  state.selected = new Set(state.tables.map((_, i) => i));
  renderTableList();
});
els.btnSelectNone.addEventListener("click", () => {
  state.selected.clear();
  renderTableList();
});

// Extract when the user has finished choosing tables.
els.btnExtract.addEventListener("click", runExtraction);

els.btnXlsx.addEventListener("click", () => doDownload("xlsx"));
els.btnCsv.addEventListener("click", () => doDownload("csv"));
els.btnOpenWeb.addEventListener("click", async () => {
  const resultId = state.result?.result_id || state.result?.resultId;
  const url = resultId
    ? `https://pdfsheetly.vip/results/${resultId}`
    : "https://pdfsheetly.vip/bank-statement-to-excel";
  await chrome.tabs.create({ url });
});

els.btnExtract.addEventListener("click", runExtraction);

els.btnSignout.addEventListener("click", async () => {
  await clearSession();
  resetToStep1();
  els.viewMain.hidden = true;
  els.viewAuth.hidden = false;
  els.email.value = "";
  els.password.value = "";
});

els.btnSettings.addEventListener("click", openSettings);
els.btnCloseSettings.addEventListener("click", () => {
  els.settings.hidden = true;
});
els.btnSaveSettings.addEventListener("click", saveSettings);

// ── Init ─────────────────────────────────────────────────

(async function init() {
  const token = await getToken();
  if (!token) {
    els.viewAuth.hidden = false;
    els.viewMain.hidden = true;
    return;
  }

  try {
    const res = await bg("SH_AUTH_STATE");
    if (res.authenticated) {
      await enterApp();
    } else {
      els.viewAuth.hidden = false;
      els.viewMain.hidden = true;
    }
  } catch {
    els.viewAuth.hidden = false;
    els.viewMain.hidden = true;
  }
})();
