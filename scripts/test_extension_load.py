#!/usr/bin/env python3
"""
Load the SheetHub extension in Chrome and verify it works end-to-end.

Uses CDP's Extensions.loadUnpacked (the --load-extension CLI flag is
ignored by recent Chrome builds).
"""
import base64, json, os, shutil, socket, struct, subprocess, sys, time, urllib.request
from urllib.parse import urlparse

EXT = "/Users/abig/Downloads/SheetHub/extension"
PROFILE = "/tmp/chrome-ext-test"
PORT = 9333
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


# ── minimal websocket client ──
def ws_connect(url):
    u = urlparse(url)
    s = socket.create_connection((u.hostname, u.port), timeout=20)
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
    """One websocket connection with an id counter."""

    def __init__(self, ws_url):
        self.s = ws_connect(ws_url)
        self.id = 0

    def call(self, method, params=None, timeout=20):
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

    def evaluate(self, expr, timeout=20):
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
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def new_tab(url):
    """Open a new tab.  Recent Chrome requires PUT for /json/new."""
    from urllib.parse import quote
    encoded = quote(url, safe="")
    last_err = None
    for method in ("PUT", "GET"):
        try:
            return http_json(f"/json/new?{encoded}", method=method)
        except Exception as e:
            last_err = e
    raise last_err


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
        r = browser.call("Extensions.loadUnpacked", {"path": EXT})
        ext_id = r.get("id")
        check("Extensions.loadUnpacked", bool(ext_id), f"id={ext_id}")
        if not ext_id:
            browser.close()
            return 1

        time.sleep(2)

        print("\n=== 2. Service worker registered ===")
        targets = http_json("/json/list")
        workers = [
            t for t in targets
            if t.get("type") == "service_worker" and ext_id in t.get("url", "")
        ]
        if not workers:
            # MV3 service workers are lazy: they only appear as a CDP target
            # once something has woken them up.  Touching the extension's
            # popup starts the worker.
            try:
                new_tab(f"chrome-extension://{ext_id}/src/popup/popup.html")
            except Exception:
                pass
            time.sleep(2)
            targets = http_json("/json/list")
            workers = [
                t for t in targets
                if t.get("type") == "service_worker" and ext_id in t.get("url", "")
            ]
        check("service worker running", bool(workers),
              workers[0]["url"].split("/")[-1] if workers else "not in target list")
        if not workers:
            print("     (worker may be dormant; continuing to wake it via messaging)")
            sw = CDP(f"ws://127.0.0.1:{PORT}/devtools/browser/{ext_id}")
            sw = None

        print("\n=== 2b. Wake the worker via the popup page ===")
        # Opening the popup page runs popup.js, which imports api.js and
        # sends SH_AUTH_STATE to the worker — that wakes it up.
        tab = new_tab(f"chrome-extension://{ext_id}/src/popup/popup.html")
        time.sleep(2.5)
        targets = http_json("/json/list")
        workers = [
            t for t in targets
            if t.get("type") == "service_worker" and ext_id in t.get("url", "")
        ]
        check("worker woken by popup", bool(workers),
              workers[0]["url"].split("/")[-1] if workers else "still dormant")
        if not workers:
            browser.close()
            return 1

        sw = CDP(workers[0]["webSocketDebuggerUrl"])
        mv = sw.evaluate("chrome.runtime.getManifest().name + ' v' + chrome.runtime.getManifest().version")
        check("manifest correct", bool(mv) and "SheetHub" in str(mv), str(mv))

        print("\n=== 3. Popup rendering ===")
        pop = CDP(tab["webSocketDebuggerUrl"])
        title = pop.evaluate("document.title")
        check("popup title", bool(title), str(title))
        state = pop.evaluate(
            "JSON.stringify({authVisible: !document.getElementById('view-auth').hidden,"
            "mainVisible: !document.getElementById('view-main').hidden,"
            "dropzone: !!document.getElementById('dropzone'),"
            "extractBtn: !!document.getElementById('btn-extract'),"
            "textLen: document.body.innerText.length})"
        )
        print(f"     state: {state}")
        st = json.loads(state) if state else {}
        check("auth view visible when signed out", st.get("authVisible") is True)
        check("main view hidden when signed out", st.get("mainVisible") is False)
        check("dropzone exists", st.get("dropzone") is True)
        check("Extract button exists", st.get("extractBtn") is True)
        check("visible text present", (st.get("textLen") or 0) > 50, f"{st.get('textLen')} chars")

        print("\n=== 4. Module import chain ===")
        # NOTE: dynamic import() is disallowed inside a ServiceWorkerGlobalScope,
        # so the import check has to run from the popup page (a Window scope).
        api_export = pop.evaluate(
            "import(chrome.runtime.getURL('src/lib/api.js'))"
            ".then(m=>JSON.stringify(Object.keys(m).sort()))"
            ".catch(e=>'ERROR: '+e)"
        )
        check("api.js importable", bool(api_export) and "ERROR" not in str(api_export), str(api_export))

        print("\n=== 5. Service worker message round-trip ===")
        # Messages must be sent from a page context — chrome.runtime.sendMessage
        # from inside the worker cannot reach the worker itself.
        ping = pop.evaluate(
            "chrome.runtime.sendMessage({type:'SH_PING'})"
            ".then(r=>JSON.stringify(r))"
            ".catch(e=>'ERROR: '+e)"
        )
        check("SH_PING responds", bool(ping) and '"ok":true' in str(ping), str(ping))

        print("\n=== 6. Unauthenticated upload rejected ===")
        # The upload happens in the popup page (binary cannot cross the
        # runtime.sendMessage boundary), so we call api.detectTables()
        # directly and expect the server to reject the anonymous user.
        deny = pop.evaluate(
            "import(chrome.runtime.getURL('src/lib/api.js'))"
            ".then(m=>m.detectTables(new File(['x'],'a.pdf',{type:'application/pdf'})))"
            ".then(r=>JSON.stringify(r))"
            ".catch(e=>'ERROR: '+e)"
        )
        check("anonymous upload does not succeed", bool(deny) and '"job_id"' not in str(deny), str(deny)[:120])

        print("\n=== 7. Static resources reachable ===")
        for path in [
            "src/popup/popup.html", "src/popup/popup.css", "src/popup/popup.js",
            "src/lib/api.js", "icons/icon128.png",
        ]:
            ok = pop.evaluate(
                f"fetch(chrome.runtime.getURL('{path}')).then(r=>r.status).catch(e=>-1)"
            )
            check(path, ok == 200, f"HTTP {ok}")

        print("\n=== 8. Settings persistence ===")
        pop.evaluate("chrome.storage.local.set({sheethub_prefs:{mode:'merge'}})")
        prefs = pop.evaluate(
            "import(chrome.runtime.getURL('src/lib/api.js')).then(m=>m.getPrefs()).then(p=>JSON.stringify(p))"
        )
        check("prefs round-trip", bool(prefs) and "merge" in str(prefs), str(prefs))

        print("\n=== 9. API module talks to the live backend ===")
        health = pop.evaluate(
            "import(chrome.runtime.getURL('src/lib/api.js'))"
            ".then(m=>m.api.health())"
            ".then(r=>JSON.stringify(r))"
            ".catch(e=>'ERROR: '+e)"
        )
        check("api.health() reaches backend", bool(health) and "ERROR" not in str(health), str(health)[:120])

        pop.close()
        sw.close()
        browser.close()

        print()
        if FAILURES:
            print(f"FAILED ({len(FAILURES)}): {FAILURES}")
            return 1
        print("ALL CHECKS PASSED - extension loads and runs")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
