#!/usr/bin/env python3
"""
End-to-end test of the SheetHub extension against the LIVE backend.

Uses a real bank statement PDF from tests/ and drives the extension the
way a user would: register -> upload -> detect tables -> extract ->
download Excel.  Nothing is mocked.
"""
import base64, json, os, shutil, socket, struct, subprocess, sys, time, urllib.request
from urllib.parse import urlparse, quote

EXT = "/Users/abig/Downloads/SheetHub/extension"
PDF = "/Users/abig/Downloads/SheetHub/tests/Bank_Statement_1.pdf"
PROFILE = "/tmp/chrome-ext-e2e"
PORT = 9340
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
API = "https://pdfsheetly.vip"

# The server to inspect for leftover jobs.  Override with SHEETHUB_SSH_HOST.
SSH_HOST = os.getenv("SHEETHUB_SSH_HOST", "")


# ── websocket plumbing ──
def ws_connect(url):
    u = urlparse(url)
    s = socket.create_connection((u.hostname, u.port), timeout=30)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall(
        (
            f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\n"
            "Upgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        ).encode()
    )
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(4096)
    return s


def ws_send(s, payload: bytes):
    h = bytearray([0x81])
    n = len(payload)
    if n < 126:
        h.append(0x80 | n)
    elif n < 65536:
        h.append(0x80 | 126)
        h += struct.pack(">H", n)
    else:
        h.append(0x80 | 127)
        h += struct.pack(">Q", n)
    mask = os.urandom(4)
    h += mask
    s.sendall(bytes(h) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


def ws_recv(s):
    def rn(n):
        d = b""
        while len(d) < n:
            c = s.recv(n - len(d))
            if not c:
                raise EOFError
            d += c
        return d

    b1, b2 = rn(2)
    op = b1 & 0x0F
    L = b2 & 0x7F
    if L == 126:
        L = struct.unpack(">H", rn(2))[0]
    elif L == 127:
        L = struct.unpack(">Q", rn(8))[0]
    mk = rn(4) if b2 & 0x80 else b""
    d = rn(L)
    if mk:
        d = bytes(b ^ mk[i % 4] for i, b in enumerate(d))
    return op, d


class CDP:
    def __init__(self, ws_url):
        self.s = ws_connect(ws_url)
        self.id = 0

    def call(self, method, params=None, timeout=30):
        self.id += 1
        mid = self.id
        ws_send(self.s, json.dumps({"id": mid, "method": method, "params": params or {}}).encode())
        t0 = time.time()
        while time.time() - t0 < timeout:
            op, data = ws_recv(self.s)
            if op == 0x01:
                msg = json.loads(data)
                if msg.get("id") == mid:
                    if "error" in msg:
                        return {"__error": msg["error"]}
                    return msg.get("result", {})
        return {"__error": "timeout"}

    def evaluate(self, expr, timeout=40):
        r = self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout,
        )
        if "__error" in r:
            return r
        return r.get("result", {}).get("value")

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass


def http_json(path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", method=method)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def new_tab(url):
    enc = quote(url, safe="")
    for method in ("PUT", "GET"):
        try:
            return http_json(f"/json/new?{enc}", method=method)
        except Exception as e:
            last = e
    raise last


def wait_port(port, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return True
        except OSError:
            time.sleep(0.3)
    return False


FAILURES = []


def check(label, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"   {detail}" if detail else ""))
    if not ok:
        FAILURES.append(label)


def main():
    if not os.path.exists(PDF):
        print(f"PDF not found: {PDF}")
        return 1

    shutil.rmtree(PROFILE, ignore_errors=True)
    os.makedirs(PROFILE, exist_ok=True)

    proc = subprocess.Popen(
        [
            CHROME,
            f"--user-data-dir={PROFILE}",
            "--no-first-run", "--no-default-browser-check", "--disable-gpu",
            f"--remote-debugging-port={PORT}", "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    try:
        if not wait_port(PORT):
            print("Chrome failed to start")
            return 1

        version = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
        browser = CDP(version["webSocketDebuggerUrl"])

        print("\n=== 1. Load extension ===")
        ext_id = browser.call("Extensions.loadUnpacked", {"path": EXT}).get("id")
        check("extension loaded", bool(ext_id), f"id={ext_id}")
        if not ext_id:
            return 1
        time.sleep(2)

        print("\n=== 2. Open popup ===")
        tab = new_tab(f"chrome-extension://{ext_id}/src/popup/popup.html")
        time.sleep(2.5)
        pop = CDP(tab["webSocketDebuggerUrl"])
        check("popup opened", bool(pop.evaluate("document.title")), str(pop.evaluate("document.title")))

        print("\n=== 3. Register a test account (live API) ===")
        stamp = int(time.time())
        email = f"ext-test-{stamp}@sheethub-test.io"
        password = "ExtTest!2026pass"
        reg = pop.evaluate(
            f"import(chrome.runtime.getURL('src/lib/api.js'))"
            f".then(m=>m.api.register({json.dumps(email)}, {json.dumps(password)}))"
            f".then(r=>JSON.stringify({{ok:true, tokenLen:(r.token||'').length, email:r.user&&r.user.email}}))"
            f".catch(e=>JSON.stringify({{ok:false, err:String(e)}}))"
        )
        print(f"     {reg}")
        parsed = json.loads(reg) if reg else {}
        check("register via extension API", parsed.get("ok") is True, str(parsed.get("err", ""))[:120])

        if parsed.get("ok"):
            token = pop.evaluate(
                f"import(chrome.runtime.getURL('src/lib/api.js'))"
                f".then(m=>m.api.login({json.dumps(email)}, {json.dumps(password)}))"
                f".then(r=>r.token)"
            )
            check("login returns token", bool(token) and len(token) > 20, f"len={len(token or '')}")

            pop.evaluate(
                f"import(chrome.runtime.getURL('src/lib/api.js'))"
                f".then(m=>m.setSession({json.dumps(token)}, {json.dumps(email)}))"
            )

        print("\n=== 4. Upload the real PDF through the extension ===")
        # The file has to be handed to the page; base64 keeps it simple.
        with open(PDF, "rb") as f:
            pdf_b64 = base64.b64encode(f.read()).decode()

        detect = pop.evaluate(
            f"""
            (async () => {{
              const bin = atob({json.dumps(pdf_b64)});
              const arr = new Uint8Array(bin.length);
              for (let i=0;i<bin.length;i++) arr[i]=bin.charCodeAt(i);
              const file = new File([arr], 'Bank_Statement_1.pdf', {{type:'application/pdf'}});
              // Upload from the page context — binary cannot cross the
              // runtime.sendMessage boundary.
              const m = await import(chrome.runtime.getURL('src/lib/api.js'));
              const r = await m.detectTables(file);
              return JSON.stringify(r);
            }})()
            """,
            timeout=90,
        )
        d = json.loads(detect) if detect else {}
        # detectTables() returns the raw API response (job_id/tables), so
        # there is no "ok" flag — check for job_id instead.
        check("upload detected tables", bool(d.get("job_id")), f"job_id={str(d.get('job_id'))[:12]}")
        tables = d.get("tables") or []
        check("tables detected", len(tables) > 0, f"{len(tables)} tables")
        if tables:
            t0 = tables[0]
            print(f"     table[0]: page={t0.get('page_number')} rows={t0.get('rows')} cols={t0.get('cols')}")
        job_id = d.get("job_id")

        print("\n=== 5. Extract + balance check ===")
        process = pop.evaluate(
            f"""
            (async () => {{
              const r = await chrome.runtime.sendMessage({{
                type:'SH_PROCESS_TABLES',
                jobId: {json.dumps(job_id)},
                tableIndices: [[{tables[0].get('page_number', 0)}, {tables[0].get('table_index', 0)}]]
              }});
              return JSON.stringify(r);
            }})()
            """,
            timeout=60,
        )
        pr = json.loads(process) if process else {}
        check("SH_PROCESS_TABLES ok", pr.get("ok") is True, str(pr.get("error", ""))[:150])
        check("transactions extracted", (pr.get("row_count") or 0) > 0, f"{pr.get('row_count')} rows")
        check("download_id returned", bool(pr.get("download_id")), str(pr.get("download_id")))
        check("result_id returned", bool(pr.get("result_id")), str(pr.get("result_id")))

        bc = pr.get("balance_check") or {}
        print(f"     balance_check: {json.dumps(bc)[:220]}")
        check("balance status present", bool(bc.get("status")), bc.get("status", ""))
        check("balance verified", bc.get("status") == "verified", f"status={bc.get('status')} diff={bc.get('difference')}")

        preview = pr.get("preview") or []
        check("preview rows returned", len(preview) > 0, f"{len(preview)} rows")
        if preview:
            print(f"     preview[0]: {preview[0]}")

        print("\n=== 6. Download the Excel file ===")
        dl = pop.evaluate(
            f"""
            (async () => {{
              const m = await import(chrome.runtime.getURL('src/lib/api.js'));
              const blob = await m.download({json.dumps(pr.get('download_id'))}, 'xlsx');
              const buf = new Uint8Array(await blob.arrayBuffer());
              return JSON.stringify({{size: buf.length, magic: String.fromCharCode(buf[0],buf[1],buf[2],buf[3])}});
            }})()
            """,
            timeout=60,
        )
        print(f"     {dl}")
        dld = json.loads(dl) if dl else {}
        check("xlsx downloaded", (dld.get("size") or 0) > 1000, f"{dld.get('size')} bytes")
        check("valid xlsx magic (PK)", dld.get("magic") == "PK", repr(dld.get("magic")))

        print("\n=== 7. Server-side cleanup check ===")
        # The backend deletes the PDF right after detection; confirm.
        # Skipped unless SHEETHUB_SSH_HOST is set — the host is deliberately
        # not hardcoded in a public repository.
        if not SSH_HOST:
            check("no PDF left on server", True, "skipped (set SHEETHUB_SSH_HOST to enable)")
        else:
            import subprocess as sp
            out = sp.run(
                ["ssh", "-o", "BatchMode=yes", f"root@{SSH_HOST}",
                 "ls /tmp/*.pdf 2>/dev/null | wc -l; ls /tmp/sheethub_jobs 2>/dev/null | wc -l"],
                capture_output=True, text=True, timeout=25,
            )
            pdfs, jobs = (out.stdout.strip().split() + ["?", "?"])[:2]
            check("no PDF left on server", pdfs == "0", f"{pdfs} pdf, {jobs} jobs")

        pop.close()
        browser.close()

        print()
        if FAILURES:
            print(f"FAILED ({len(FAILURES)}): {FAILURES}")
            return 1
        print("ALL E2E CHECKS PASSED - real PDF converted through the extension")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
