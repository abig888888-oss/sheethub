/**
 * SheetHub extension — API client.
 *
 * Talks to the SheetHub backend.  The extension is deliberately thin:
 * all PDF parsing happens server-side in `backend/` (pdfplumber +
 * balance_check + classification), because porting that to the browser
 * would mean shipping a WASM build of pdfplumber and reimplementing the
 * balance reconciliation — a lot of surface area for no user benefit.
 *
 * Note: in this version the file DOES leave the user's machine (it is
 * uploaded to our server and deleted right after the tables are detected,
 * same as the website).  The store listing must not claim "files never
 * leave your computer".  See docs/plugin/插件隐私与商店文案.md.
 *
 * API contract (verified against backend/main.py on 2026-11-30):
 *   POST /api/convert/v2              multipart(file)        -> {job_id, tables:[{id,page_number,rows,cols,...}]}
 *   POST /api/convert/v2/process      form(job_id, table_indices) -> {ok, transactions, preview, balance_check, download_id, result_id}
 *   GET  /api/download/{download_id}?fmt=xlsx|csv          -> file bytes
 *   GET  /api/quota                                          -> {pages_left, max_pages, authenticated}
 *
 * The API lives on the SAME origin as the site — nginx proxies /api to
 * the FastAPI service.  There is no api. subdomain.
 */

const DEFAULT_API = "https://pdfsheetly.vip";

const TOKEN_KEY = "sheethub_token";
const EMAIL_KEY = "sheethub_email";
const API_KEY = "sheethub_api_base";
const PREFS_KEY = "sheethub_prefs";

export const DEFAULT_PREFS = {
  // "independent" = one PDF -> one Excel; "merge" = all tables -> one Excel
  mode: "independent",
};

async function apiBase() {
  const { [API_KEY]: stored } = await chrome.storage.local.get([API_KEY]);
  return stored || DEFAULT_API;
}

export async function getToken() {
  const { [TOKEN_KEY]: token } = await chrome.storage.local.get([TOKEN_KEY]);
  return token || "";
}

export async function getEmail() {
  const { [EMAIL_KEY]: email } = await chrome.storage.local.get([EMAIL_KEY]);
  return email || "";
}

export async function setSession(token, email) {
  await chrome.storage.local.set({ [TOKEN_KEY]: token, [EMAIL_KEY]: email });
}

export async function clearSession() {
  await chrome.storage.local.remove([TOKEN_KEY, EMAIL_KEY]);
}

export async function getPrefs() {
  const { [PREFS_KEY]: prefs } = await chrome.storage.local.get([PREFS_KEY]);
  return { ...DEFAULT_PREFS, ...(prefs || {}) };
}

export async function setPrefs(patch) {
  const current = await getPrefs();
  await chrome.storage.local.set({ [PREFS_KEY]: { ...current, ...patch } });
}

/**
 * Perform an API request with the stored bearer token.
 * Throws an Error with `.code` set so callers can distinguish
 * "needs login" from "server error" from "network down".
 */
async function request(path, { method = "GET", body, headers = {} } = {}) {
  const base = await apiBase();
  const token = await getToken();

  const finalHeaders = { ...headers };
  if (token) finalHeaders["Authorization"] = `Bearer ${token}`;

  let payload = body;
  if (body && !(body instanceof FormData)) {
    finalHeaders["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let res;
  try {
    res = await fetch(`${base}${path}`, { method, headers: finalHeaders, body: payload });
  } catch (e) {
    const err = new Error("Cannot reach SheetHub. Check your connection.");
    err.code = "network";
    throw err;
  }

  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }

  if (!res.ok) {
    const err = new Error((data && data.error) || `Request failed (${res.status})`);
    err.code = (data && data.code) || (res.status === 401 ? "unauthorized" : "http_error");
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export const api = {
  health: () => request("/api/health"),
  me: () => request("/api/me"),
  quota: () => request("/api/quota"),
  register: (email, password) =>
    request("/api/register", { method: "POST", body: { email, password } }),
  login: (email, password) =>
    request("/api/login", { method: "POST", body: { email, password } }),
  googleAuth: (credential) =>
    request("/api/auth/google", { method: "POST", body: { credential } }),
  results: (resultId) => request(`/api/results/${resultId}`),
};

/**
 * Step 1 of the conversion flow: upload the PDF, detect tables.
 * Returns { job_id, tables: [{id, page_number, rows, cols, preview}] }.
 *
 * NOTE: this must be called from a page context (the popup), NOT from the
 * service worker.  chrome.runtime.sendMessage serialises messages as JSON,
 * which cannot carry binary — a File or ArrayBuffer arrives as an empty
 * object.  The popup has DOM access to the File and can upload directly.
 */
export async function detectTables(file) {
  const form = new FormData();
  // FormData.append() requires a Blob.  A File IS a Blob, but if we were
  // handed a plain Blob we must not pass a filename that isn't a string.
  const name = file && file.name ? file.name : "statement.pdf";
  form.append("file", file, name);
  return request("/api/convert/v2", { method: "POST", body: form });
}

/**
 * Step 2: extract + classify the selected tables.
 *
 * The backend declares job_id and table_indices as Form(...) fields, so
 * they must be sent as multipart/form-data — NOT as query params.
 *
 * `tableIndices` must be an array of [page_number, table_index] PAIRS —
 * the backend does `for page, table_idx in indices`.  A flat list of
 * indices fails with "cannot unpack non-iterable int object".
 */
export async function processTables(jobId, tableIndices) {
  const form = new FormData();
  form.append("job_id", jobId);
  form.append("table_indices", JSON.stringify(tableIndices));
  return request("/api/convert/v2/process", { method: "POST", body: form });
}

/**
 * Download the extracted rows as XLSX or CSV.
 * `downloadId` comes back from processTables as `download_id`
 * (a short 8-char id) — it is NOT the same as `result_id`.
 * Returns the blob so the caller can hand it to chrome.downloads.
 */
export async function download(downloadId, fmt) {
  const base = await apiBase();
  const token = await getToken();
  const res = await fetch(`${base}/api/download/${downloadId}?fmt=${fmt}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    const err = new Error(`Download failed (${res.status})`);
    err.code = res.status === 401 ? "unauthorized" : "http_error";
    throw err;
  }
  return res.blob();
}
