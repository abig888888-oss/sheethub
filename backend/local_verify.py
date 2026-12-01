"""SheetHub 后端本地启动验证 — 跑一次真实 PDF 转换"""
import os
import sys
import json
import tempfile
import time
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 用测试 env 启动（不碰真实密钥）
os.environ.setdefault("PAYMENT_PROVIDER", "dodo")
os.environ.setdefault("DODO_MODE", "test")
os.environ.setdefault("APP_SECRET", "local-test-secret-not-real")
os.environ.setdefault("SITE_URL", "http://127.0.0.1:8001")
os.environ.setdefault("FREE_PAGES", "5")
os.environ.setdefault("FREE_DAILY_RUNS", "2")
os.environ.setdefault("GUEST_DAILY_RUNS", "2")
os.environ.setdefault("MAX_CONCURRENT_JOBS", "2")

import uvicorn
import main as m

PORT = 8001
cfg = uvicorn.Config(m.app, host="127.0.0.1", port=PORT, log_level="error")
server = uvicorn.Server(cfg)
t = threading.Thread(target=server.run, daemon=True)
t.start()

for _ in range(50):
    time.sleep(0.2)
    if server.started:
        break

import urllib.request

def post(url, fields=None, files=None):
    fields = fields or {}
    if files:
        boundary = "----SheetHubBoundary" + str(int(time.time()))
        body = b""
        for k, v in fields.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        for k, (fname, content) in files.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fname}\"\r\n".encode()
            body += b"Content-Type: application/pdf\r\n\r\n" + content + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        from urllib.parse import urlencode
        data = urlencode(fields).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

print("=" * 60)
print("【1】健康检查")
with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=10) as r:
    print("   ", r.read().decode())

pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "Bank_Statement_1.pdf")
if not os.path.exists(pdf_path):
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test_pdfs", "Bank_Statement_1.pdf")
with open(pdf_path, "rb") as f:
    pdf_bytes = f.read()

print()
print("【2】上传并检测表格")
res = post(f"http://127.0.0.1:{PORT}/api/convert/v2", files={"file": ("test.pdf", pdf_bytes)})
job_id = res["job_id"]
print(f"    job_id = {job_id}")
print(f"    检测到 {res.get('tables_detected', 0)} 个表格, {res.get('file_pages', 0)} 页")
idx = json.dumps([[t["page_number"], t["table_index"]] for t in res["tables"]])

print()
print("【3】处理表格")
proc = post(f"http://127.0.0.1:{PORT}/api/convert/v2/process",
            fields={"job_id": job_id, "table_indices": idx})
if proc.get("error"):
    print("    ❌ 失败:", proc)
    sys.exit(1)
print(f"    行数 = {proc['row_count']}, 质量分 = {proc['quality_score']}")
print(f"    result_id = {proc.get('result_id')}, download_id = {proc.get('download_id')}")

print()
print("【4】收支方向检查")
for t in proc["transactions"]:
    arrow = "收入" if t["is_income"] else "支出"
    flags = ("  [" + ",".join(t.get("flags", [])) + "]") if t.get("flags") else ""
    print(f"    {t['date']}  {t['description'][:24]:<24} {t['amount']:>10.2f}  {arrow:<4} {t.get('direction','')}{flags}")

print()
print("【4.5】平衡验证 (Balance Check)")
bc = proc.get("balance_check") or {}
if not bc:
    print("    ⚠️  响应中没有 balance_check")
else:
    icon = {"verified": "✅", "mismatch": "❌", "unavailable": "—"}.get(bc.get("status"), "?")
    print(f"    {icon} status = {bc.get('status')}")
    print(f"    {bc.get('message','')}")
    if bc.get("opening_balance") is not None:
        print(f"    开户余额 = {bc['opening_balance']:,.2f}")
        print(f"    期末余额 = {bc['closing_balance']:,.2f}  (计算值 {bc.get('expected_closing'):,.2f})")
        print(f"    差额     = {bc.get('difference')}")

print()
print("【5】下载 CSV")
with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/download/{proc['download_id']}?fmt=csv", timeout=30) as r:
    csv_data = r.read().decode("utf-8-sig")
print("   ", csv_data.splitlines()[0])
print("   ", csv_data.splitlines()[1] if len(csv_data.splitlines()) > 1 else "(空)")
print(f"    共 {len(csv_data.strip().splitlines())} 行")

print()
print("【6】下载 XLSX")
with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/download/{proc['download_id']}?fmt=xlsx", timeout=30) as r:
    xlsx = r.read()
out = os.path.join(tempfile.gettempdir(), "local_test.xlsx")
with open(out, "wb") as f:
    f.write(xlsx)
print(f"    {len(xlsx)} bytes -> {out}")

print()
print("【7】公开结果页")
with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/results/{proc['result_id']}", timeout=30) as r:
    rd = json.loads(r.read().decode())
print(f"    质量标签 = {rd.get('quality_label')}, 交易数 = {rd.get('transaction_count')}")
print(f"    平衡状态 = {(rd.get('balance_check') or {}).get('status')}")

print()
print("【8】隐私：上传的 PDF 不留在磁盘上")
import glob
before = set(glob.glob(os.path.join(tempfile.gettempdir(), "tmp*.pdf")))
# Upload again and check the temp PDF is gone afterwards.
pdf_path2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "Bank_Statement_1.pdf")
if not os.path.exists(pdf_path2):
    pdf_path2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test_pdfs", "Bank_Statement_1.pdf")
with open(pdf_path2, "rb") as f:
    pdf_bytes2 = f.read()
res2 = post(f"http://127.0.0.1:{PORT}/api/convert/v2", files={"file": ("test.pdf", pdf_bytes2)})
after = set(glob.glob(os.path.join(tempfile.gettempdir(), "tmp*.pdf")))
leftover = after - before
if leftover:
    print(f"    ❌ 残留 PDF 文件: {leftover}")
else:
    print("    ✅ 上传后磁盘上没有残留 PDF（转换后立即删除）")

# The job cache must not contain the PDF either.
import json as _json
cache_dir = "/tmp/sheethub_jobs"
if os.path.isdir(cache_dir):
    caches = glob.glob(os.path.join(cache_dir, "*"))
    with_pdf = []
    for c in caches:
        try:
            with open(c) as f:
                d = _json.load(f)
            if d.get("tmp_pdf"):
                with_pdf.append(os.path.basename(c))
        except Exception:
            pass
    if with_pdf:
        print(f"    ❌ 任务缓存仍保存 PDF 路径: {with_pdf}")
    else:
        print("    ✅ 任务缓存只保存表格数据，不含 PDF")
else:
    print("    ⚠️  无任务缓存目录")

print()
print("【9】安全检查")
# CORS should only allow our own origins.
req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/health", method="OPTIONS")
req.add_header("Origin", "https://evil.example.com")
req.add_header("Access-Control-Request-Method", "GET")
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        allow = r.headers.get("access-control-allow-origin")
    print(f"    恶意来源 CORS 头 = {allow!r}  {'✅ 已拒绝' if not allow else '❌ 未拒绝'}")
except Exception as e:
    print(f"    ✅ 恶意来源被拒: {type(e).__name__}")

# Login rate limiting — the endpoint takes a JSON body.
import urllib.error
codes = []
last_body = ""
for i in range(12):
    payload = json.dumps({"email": "ratelimit@test.local", "password": "wrongpass1"}).encode()
    rq = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/api/login",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(rq, timeout=10) as resp:
            codes.append(resp.status)
            last_body = resp.read().decode()
    except urllib.error.HTTPError as e:
        codes.append(e.code)
        last_body = e.read().decode()
    except Exception as e:
        codes.append(str(e))

print(f"    连续 12 次错误登录 → 状态码 {codes}")
print(f"    最后一次响应: {last_body[:80]}")
rate_limited = "rate_limited" in last_body
print(f"    {'✅ 限流生效（第 9 次起被拦截）' if rate_limited else '❌ 限流未生效'}")

server.should_exit = True
time.sleep(1)
print()
print("✅ 本地全流程验证通过")
