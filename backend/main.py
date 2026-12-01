"""SheetHub API — Bank statement / PDF to Excel. Reuses SubtitleHub auth + Dodo pattern."""

import os
import io
import json
import time
import uuid
import hmac
import hashlib
import tempfile
import shutil
import re
import threading
from datetime import datetime
from collections import defaultdict, deque
from fastapi import FastAPI, Request, Header, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
import auth
from classification import classify_transactions, transactions_to_dict
from balance_check import check_multiple_tables
from validation import (
    detect_tables_in_pdf, extract_table_from_pdf,
    identify_transaction_columns, extract_transactions_from_table,
    validate_transactions
)

app = FastAPI(title="SheetHub API")

# --- CORS: allow only the site's own origins (plus localhost for dev) ---
# A wildcard origin combined with Bearer-token auth lets any third-party page
# drive the API with a logged-in user's token.
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "https://pdfsheetly.vip,https://www.pdfsheetly.vip,"
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


# --- Login / register rate limiting ---
# In-memory sliding window. Enough for a single-process uvicorn deployment and
# stops brute-force attempts against the email/password endpoints.
_RATE_LIMIT_WINDOW = 15 * 60      # 15 minutes
_RATE_LIMIT_MAX_ATTEMPTS = 8      # per identifier, per window
_rate_buckets: dict = defaultdict(deque)
_rate_lock = threading.Lock()


def _rate_limit_hit(key: str) -> bool:
    """True when this key has exceeded the allowed attempts in the window."""
    now = time.time()
    cutoff = now - _RATE_LIMIT_WINDOW
    with _rate_lock:
        bucket = _rate_buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= _RATE_LIMIT_MAX_ATTEMPTS:
            return True
        bucket.append(now)
        # Keep the dict from growing without bound.
        if len(_rate_buckets) > 10_000:
            for k in [k for k, v in _rate_buckets.items() if not v or v[-1] < cutoff]:
                _rate_buckets.pop(k, None)
    return False


def _rate_limit_key(request: Request, email: str) -> str:
    return f"login:{_client_ip(request)}:{email.strip().lower()}"

# ---- products: pages, not minutes (aligned to 2026 market) ----
PRODUCTS = {
    "starter": {"name": "Starter 600 pages", "pages": 600, "price": "$12", "price_id": "starter"},
    "pro": {"name": "Bookkeeper 2500 pages", "pages": 2500, "price": "$29", "price_id": "pro_monthly"},
    "lifetime": {"name": "Lifetime 4000 pages", "pages": 4000, "price": "$99", "price_id": "lifetime"}
}

FREE_PAGES = float(os.getenv("FREE_PAGES", "5"))
FREE_DAILY_RUNS = int(os.getenv("FREE_DAILY_RUNS", "5"))
GUEST_DAILY_RUNS = int(os.getenv("GUEST_DAILY_RUNS", "5"))
# Lifetime trial: 5 pages total, no daily refresh (anti-brush)
FREE_LIFETIME_PAGES = float(os.getenv("FREE_LIFETIME_PAGES", os.getenv("FREE_PAGES", "5")))
GUEST_LIFETIME_RUNS = int(os.getenv("GUEST_LIFETIME_RUNS", "2"))
GUEST_LIFETIME_PAGES = float(os.getenv("GUEST_LIFETIME_PAGES", "2"))


def _client_ip(request: Request) -> str:
    # Cloudflare in front: real user IP is in CF-Connecting-IP, not XFF edge IP.
    # Without this all guests behind the same edge POP share one quota bucket.
    for h in ("cf-connecting-ip", "true-client-ip", "x-real-ip"):
        v = request.headers.get(h)
        if v:
            return v.split(",")[0].strip()
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _current_user(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return auth.verify_token(authorization[7:])


def _is_admin(u) -> bool:
    admins = os.getenv("ADMIN_EMAILS", "").lower()
    return bool(u and (u.get("email") or "").lower() in admins)


def _record(u, ip, pages: float = 0.0):
    if u and _is_admin(u):
        return
    auth.record_usage(u["sub"] if u else None, ip, pages=pages)


def _provider_product_id(key: str) -> str:
    p = PRODUCTS.get(key, {})
    env_key = f"DODO_PRODUCT_{key.upper()}"
    return (os.getenv(env_key, "") or p.get("price_id", "") or key).strip()


def _dodo_api_base() -> str:
    explicit = os.getenv("DODO_API_BASE", "").strip()
    if explicit:
        return explicit.rstrip("/")
    key = os.getenv("DODO_API_KEY", "").strip()
    if key.startswith("dodo_test_") or os.getenv("DODO_MODE", "").lower() in ("test", "sandbox", "dev"):
        return "https://test.dodopayments.com"
    return "https://live.dodopayments.com"


_last_payment_error = ""


def _dodo_checkout_url(purchase_id: str, purchase, customer_email: str = ""):
    global _last_payment_error
    import urllib.request as _urlreq
    import urllib.error as _urlerr
    api_key = os.getenv("DODO_API_KEY", "").strip()
    if not api_key:
        _last_payment_error = "missing DODO_API_KEY"
        return None
    product_id = _provider_product_id(purchase["product"])
    success_url = os.getenv("SITE_URL", "http://127.0.0.1:3001").rstrip("/") + "/?purchase=" + purchase_id + "&status=success"
    payload = {
        "product_cart": [{"product_id": product_id, "quantity": 1}],
        "return_url": success_url,
        "metadata": {"purchase_id": purchase_id},
    }
    if customer_email:
        payload["customer"] = {"email": customer_email}
    try:
        req = _urlreq.Request(
            _dodo_api_base() + "/checkouts",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )
        with _urlreq.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
        return data.get("checkout_url") or data.get("url")
    except Exception as e:
        _last_payment_error = str(e)[:500]
        print("[dodo]", _last_payment_error)
        return None


class RegisterReq(BaseModel):
    email: str
    password: str


class LoginReq(BaseModel):
    email: str
    password: str


class GoogleAuthReq(BaseModel):
    credential: str


class PurchaseReq(BaseModel):
    product: str
    pages: float = 0


# Job caches hold the extracted table data between the detect step and the
# process step.  A user who abandons the flow would leave theirs behind
# forever, so anything older than this gets swept.
JOB_TTL_SECONDS = 60 * 30  # 30 minutes


def _sweep_expired_jobs(cache_dir: str, ttl_seconds: int) -> int:
    """Delete job cache files older than ttl_seconds. Returns count removed."""
    removed = 0
    try:
        entries = os.listdir(cache_dir)
    except OSError:
        return 0
    cutoff = time.time() - ttl_seconds
    for name in entries:
        path = os.path.join(cache_dir, name)
        try:
            if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                os.unlink(path)
                removed += 1
        except OSError:
            pass
    return removed


@app.get("/api/health")
def health():
    return {"ok": True, "service": "sheethub"}


@app.get("/api/me")
def me(authorization: str | None = Header(default=None), request: Request = None):
    u = _current_user(authorization)
    if not u:
        return {"authenticated": False}
    if _is_admin(u):
        return {"authenticated": True, "admin": True,
                "user": {"email": u.get("email"), "pages_left": 9999}, "usage": {"runs_today": 0}}
    paid = auth.has_paid_purchase(u["sub"])
    used = auth.get_lifetime_pages(u["sub"], None)
    left = auth.user_pages(u["sub"]) if paid else max(0.0, auth.FREE_LIFETIME_PAGES - used)
    return {"authenticated": True, "user": {"email": u.get("email"), "pages_left": left},
            "usage": {"runs_today": used, "pages_used": used}}


@app.get("/api/quota")
def quota(authorization: str | None = Header(default=None), request: Request = None):
    ip = _client_ip(request) if request else "unknown"
    u = _current_user(authorization)
    if u and _is_admin(u):
        return {"authenticated": True, "runs_today": 0, "pages_left": 9999, "max_runs": 999,
                "pages_used": 0, "max_pages": 9999}
    if u:
        paid = auth.has_paid_purchase(u["sub"])
        used = auth.get_lifetime_pages(u["sub"], None)
        if paid:
            return {"authenticated": True, "runs_today": used, "pages_used": used,
                    "pages_left": auth.user_pages(u["sub"]), "max_runs": 999,
                    "max_pages": 9999}
        return {"authenticated": True, "runs_today": used, "pages_used": used,
                "pages_left": max(0.0, auth.FREE_LIFETIME_PAGES - used),
                "max_runs": auth.FREE_LIFETIME_PAGES, "max_pages": auth.FREE_LIFETIME_PAGES}
    used = auth.get_lifetime_pages(None, ip)
    return {"authenticated": False, "runs_today": used, "pages_used": used, "pages_left": 0,
            "max_runs": auth.GUEST_LIFETIME_RUNS, "max_pages": auth.GUEST_LIFETIME_PAGES}


@app.post("/api/register")
def register(r: RegisterReq, request: Request = None):
    if request is not None and _rate_limit_hit(_rate_limit_key(request, r.email)):
        return {"error": "Too many attempts. Please wait a few minutes and try again.",
                "code": "rate_limited"}
    uid, err = auth.create_user(r.email, r.password)
    if err:
        return {"error": err}
    from auth import find_user
    row = find_user(r.email)
    token = auth.make_token(row["id"], row["email"])
    return {"token": token, "user": {"email": row["email"]}}


@app.post("/api/login")
def login(r: LoginReq, request: Request = None):
    if request is not None and _rate_limit_hit(_rate_limit_key(request, r.email)):
        return {"error": "Too many attempts. Please wait a few minutes and try again.",
                "code": "rate_limited"}
    from auth import find_user, verify_password
    row = find_user(r.email)
    if not row or not verify_password(r.password, row["password_hash"]):
        return {"error": "Invalid email or password"}
    token = auth.make_token(row["id"], row["email"])
    return {"token": token, "user": {"email": row["email"]}}


@app.post("/api/auth/google")
def google_auth(g: GoogleAuthReq):
    """Sign in / register with a Google ID token (from GIS button)."""
    import urllib.request as _urlreq
    import urllib.parse as _urlparse
    credential = (g.credential or "").strip()
    if not credential:
        return {"error": "Missing Google credential"}
    try:
        verify_url = "https://oauth2.googleapis.com/tokeninfo?" + _urlparse.urlencode(
            {"id_token": credential}
        )
        with _urlreq.urlopen(verify_url, timeout=15) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return {"error": "Google verification failed. Please try again."}
    email = (info.get("email") or "").strip().lower()
    if not email:
        return {"error": "Google account has no verified email"}
    if str(info.get("email_verified", "true")).lower() not in ("true", "1"):
        return {"error": "Google email is not verified"}
    expected = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if expected and info.get("aud") and info["aud"] != expected:
        return {"error": "Google sign-in was issued for a different app"}
    row = auth.get_or_create_oauth_user(email, provider="google")
    token = auth.make_token(row["id"], row["email"])
    return {"token": token, "user": {"email": row["email"]}}


def _extract_tables(pdf_bytes: bytes, max_pages: int = 10):
    """Extract tables via pdfplumber, fallback to text lines. Returns {pages, rows, columns, preview}."""
    import pdfplumber
    rows = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        n = min(len(pdf.pages), max_pages)
        for pi in range(n):
            page = pdf.pages[pi]
            tables = page.extract_tables() or []
            for t in tables:
                for r in t:
                    clean = [(c or "").strip() for c in r]
                    if any(clean):
                        rows.append(clean)
            if not tables:
                text = page.extract_text() or ""
                for ln in text.split("\n"):
                    ln = ln.strip()
                    if ln:
                        # naive split: comma/semicolon/2+ spaces
                        import re
                        parts = re.split(r"\s{2,}|\t|;|\|", ln)
                        if len(parts) == 1 and "," in ln:
                            parts = [p.strip() for p in ln.split(",")]
                        rows.append([p.strip() for p in parts if p.strip()][:8])
    # normalize columns
    width = max((len(r) for r in rows), default=0)
    norm = [r + [""] * (width - len(r)) for r in rows]
    return {"pages": n, "row_count": len(norm), "col_count": width, "preview": norm[:50], "all": norm}


@app.post("/api/convert")
async def convert(request: Request, file: UploadFile = File(...), authorization: str | None = Header(default=None)):
    ip = _client_ip(request)
    u = _current_user(authorization)
    # quota: lifetime trial, no daily refresh. Guests 2 pages total, users 5 pages total, then pay.
    if not u:
        used = auth.get_lifetime_pages(None, ip)
        if used >= auth.GUEST_LIFETIME_PAGES:
            return {"error": "Free guest trial used up (2 pages total). Create a free account for 5 pages.", "code": "auth_required", "upgrade": True}
    else:
        if not _is_admin(u):
            if auth.has_paid_purchase(u["sub"]):
                if auth.user_pages(u["sub"]) <= 0:
                    return {"error": "Page pack used up. Buy more pages to continue.", "code": "quota_exceeded", "upgrade": True}
            else:
                used = auth.get_lifetime_pages(u["sub"], None)
                if used >= auth.FREE_LIFETIME_PAGES:
                    return {"error": "Free trial used up (5 pages total). Buy a pack to continue.", "code": "quota_exceeded", "upgrade": True}
    data = await file.read()
    if len(data) > 50 * 1024 * 1024:
        return {"error": "File too large (max 50MB)"}
    if not (file.filename or "").lower().endswith(".pdf"):
        return {"error": "Only PDF supported in MVP (bank statements, invoices)"}
    try:
        out = _extract_tables(data)
    except Exception as e:
        return {"error": f"Parse failed: {str(e)[:200]}"}
    pages_used = max(1.0, float(out["pages"]))
    _record(u, ip, pages=pages_used)
    # save full result to temp for download (1h)
    jid = uuid.uuid4().hex[:8]
    tmp = os.path.join(tempfile.gettempdir(), f"sheet_{jid}.json")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out["all"], f)
    return {"ok": True, "job_id": jid, "pages": out["pages"], "row_count": out["row_count"],
            "col_count": out["col_count"], "preview": out["preview"],
            "free": (u is None)}


@app.get("/api/download/{job_id}")
def download(job_id: str, fmt: str = "xlsx"):
    import re
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", job_id or ""):
        return {"error": "Invalid download link"}
    if fmt not in ("xlsx", "csv"):
        return {"error": "Invalid format"}
    tmp = os.path.join(tempfile.gettempdir(), f"sheet_{job_id}.json")
    if not os.path.exists(tmp):
        return {"error": "Expired, please re-upload"}
    with open(tmp, encoding="utf-8") as f:
        rows = json.load(f)
    out_path = os.path.join(tempfile.gettempdir(), f"sheet_{job_id}.{fmt}")
    # Normalize rows to a stable column order (rows may be dicts or lists)
    if rows and isinstance(rows[0], dict):
        columns = ["date", "description", "amount", "direction", "flags"]
        extra = [k for k in rows[0].keys() if k not in columns]
        columns = columns + extra
        matrix = []
        for r in rows:
            row = []
            for k in columns:
                v = r.get(k, "")
                if isinstance(v, (list, tuple)):
                    v = ", ".join(str(x) for x in v)
                elif isinstance(v, dict):
                    v = json.dumps(v, ensure_ascii=False)
                row.append(v)
            matrix.append(row)
    else:
        columns = None
        matrix = [list(r) if isinstance(r, (list, tuple)) else [r] for r in rows]

    if fmt == "csv":
        import csv
        with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if columns:
                w.writerow(columns)
            w.writerows(matrix)
    else:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        if columns:
            ws.append(columns)
        for row in matrix:
            ws.append(row)
        wb.save(out_path)
    return FileResponse(out_path, filename=f"converted.{fmt}")


@app.post("/api/purchase")
def purchase(r: PurchaseReq, authorization: str | None = Header(default=None)):
    u = _current_user(authorization)
    if not u:
        return {"error": "Sign in to buy a pack"}
    prod = PRODUCTS.get(r.product)
    if not prod:
        return {"error": "Unknown product"}
    pid = auth.create_purchase(u["sub"], r.product, prod["pages"])
    return {"purchase_id": pid, "status": "pending"}


@app.get("/api/checkout/{purchase_id}")
def checkout_page(purchase_id: str, authorization: str | None = Header(default=None)):
    u = _current_user(authorization)
    if not u:
        return {"error": "Sign in first"}
    purchase = auth.get_purchase(purchase_id)
    if not purchase or purchase["user_id"] != u["sub"]:
        return {"error": "Purchase not found"}
    if purchase["status"] == "paid":
        return {"error": "Already paid"}
    url = _dodo_checkout_url(purchase_id, purchase, customer_email=u.get("email", ""))
    if url:
        return {"redirect": url}
    return {"error": f"Checkout not configured yet: {_last_payment_error}"}


@app.post("/api/webhook/payment")
async def payment_webhook(request: Request):
    provider = os.getenv("PAYMENT_PROVIDER", "sandbox").lower()
    if provider not in ("dodo",):
        return {"error": "provider not configured"}
    secret = os.getenv("DODO_WEBHOOK_SECRET", "")
    body = await request.body()
    try:
        payload = json.loads(body.decode() or "{}")
    except Exception:
        return {"error": "Invalid payload"}
    headers = {k.lower(): v for k, v in request.headers.items()}
    # standard webhooks verify
    try:
        import base64
        wid = headers.get("webhook-id", "")
        ts = headers.get("webhook-timestamp", "")
        sig = headers.get("webhook-signature", "")
        if not (wid and ts and sig):
            return {"error": "Missing signature"}
        unsigned = f"{wid}.{ts}.".encode() + body
        sec = secret[6:] if secret.startswith("whsec_") else secret
        key = base64.b64decode(sec)
        expect = base64.b64encode(hmac.new(key, unsigned, hashlib.sha256).digest()).decode()
        ok = any(hmac.compare_digest(expect, s.strip().split(" ")[-1]) for s in sig.split(","))
        if not ok:
            return {"error": "Invalid signature"}
    except Exception as e:
        return {"error": f"verify failed: {e}"}
    event_type = str(payload.get("type") or "")
    if event_type and event_type not in ("payment.succeeded", "subscription.renewed", "payment.completed"):
        return {"ok": True, "ignored": event_type}
    data = payload.get("data") or {}
    meta = data.get("metadata") or payload.get("metadata") or {}
    purchase_id = meta.get("purchase_id") or data.get("purchase_id")
    if not purchase_id:
        return {"error": "No purchase id"}
    auth.complete_purchase(purchase_id)
    return {"ok": True}


# ===========================================================================
# PHASE 1 ENDPOINTS: Multi-table detection, classification, validation
# ===========================================================================

MAX_FILE_MB = 50


@app.post("/api/convert/v2")
async def convert_v2(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
    request: Request = None
):
    """
    Enhanced convert endpoint with:
    - Multi-table detection
    - Automatic classification
    - Data validation
    - Quality scoring
    """
    u = _current_user(authorization)
    ip = _client_ip(request)
    
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        return {"error": "Only PDF files are supported", "code": "invalid_format"}
    
    try:
        # Read file
        content = await file.read()
        file_size = len(content)
        
        if file_size > MAX_FILE_MB * 1024 * 1024:
            return {"error": f"File exceeds {MAX_FILE_MB}MB limit", "code": "file_too_large"}
        
        # Save temporarily. The file is deleted as soon as the table list has
        # been detected (see below) — the job cache keeps only the extracted
        # table data, never the PDF itself.
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            # Step 1: Detect tables
            tables = detect_tables_in_pdf(tmp_path)

            if not tables:
                # Nothing to extract — drop the PDF right away.
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                return {
                    "error": "No tables detected in PDF",
                    "code": "no_tables",
                    "hint": "This PDF might not contain structured table data"
                }
            
            # Prepare response with table detection results
            response = {
                "job_id": str(uuid.uuid4()),
                "fileName": file.filename,
                "file_pages": len(tables),
                "tables_detected": len(tables),
                "tables": [
                    {
                        "id": f"{t.page_number}_{t.table_index}",
                        "page_number": t.page_number,
                        "table_index": t.table_index,
                        "rows": t.rows,
                        "cols": t.cols,
                        "preview": t.preview,
                        "confidence": t.confidence,
                    }
                    for t in tables
                ],
                "step": "table_selection",
            }
            
            # Save job metadata for next step.
            # NOTE: we store the *extracted table data*, not the PDF path, so
            # the uploaded bank statement can be deleted from disk right after
            # detection. Nothing about the user's document outlives the
            # conversion — which is exactly what the privacy copy promises.
            job_id = response["job_id"]
            cache_dir = "/tmp/sheethub_jobs"
            os.makedirs(cache_dir, exist_ok=True)
            cache_path = os.path.join(cache_dir, job_id)

            with open(cache_path, "w") as f:
                json.dump({
                    "filename": file.filename,
                    "file_size": file_size,
                    "tables": [
                        {
                            "page": t.page_number,
                            "index": t.table_index,
                            "rows": t.rows,
                            "cols": t.cols,
                            "data": t.data,
                        }
                        for t in tables
                    ],
                    "user_id": u["sub"] if u else None,
                    "ip": ip,
                    "created_at": str(datetime.now()),
                }, f)

            # The PDF has served its purpose — remove it from disk now.
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

            # A job that is never processed (user closes the page after
            # table detection) would leave its extracted table data in
            # /tmp forever.  Sweep anything older than the TTL.
            _sweep_expired_jobs(cache_dir, JOB_TTL_SECONDS)

            # Deduct pages from quota
            estimated_pages = max(1.0, len(tables))
            _record(u, ip, pages=estimated_pages)

            return response
        except Exception as e:
            print(f"[convert_v2] Inner error: {e}")
            # Make sure a failed conversion never leaves the PDF behind.
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    except Exception as e:
        print(f"[convert_v2] Error: {e}")
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        return {"error": str(e), "code": "conversion_error"}


@app.post("/api/convert/v2/process")
async def convert_v2_process(
    job_id: str = Form(...),
    table_indices: str = Form(...),
    authorization: str | None = Header(default=None),
    request: Request = None
):
    """
    Second step: User selects tables and we extract + classify them
    """
    u = _current_user(authorization)
    ip = _client_ip(request)
    
    try:
        # Load job metadata
        cache_dir = "/tmp/sheethub_jobs"
        cache_path = os.path.join(cache_dir, job_id)
        
        if not os.path.exists(cache_path):
            return {"error": "Job not found or expired", "code": "job_expired"}
        
        with open(cache_path, "r") as f:
            job_data = json.load(f)

        # The source PDF was deleted right after table detection; the job file
        # holds the extracted table data instead.
        cached_tables = job_data.get("tables") or []
        if not cached_tables:
            return {"error": "Job not found or expired", "code": "job_expired"}

        # Parse table indices
        try:
            indices = json.loads(table_indices)
        except:
            return {"error": "Invalid table indices", "code": "invalid_input"}

        # Extract and process selected tables
        all_transactions = []
        all_validation_results = []
        tables_for_balance = []   # (table, columns, transactions) for reconciliation

        for page, table_idx in indices:
            # Look up the cached table
            table = None
            for ct in cached_tables:
                if ct.get("page") == page and ct.get("index") == table_idx:
                    table = ct.get("data")
                    break
            if not table:
                continue

            # Identify columns
            columns = identify_transaction_columns(table)

            # Extract transactions
            transactions, errors = extract_transactions_from_table(table, columns)

            if errors:
                print(f"[errors] Table {page}:{table_idx} - {errors}")

            if transactions:
                # Enrich transactions (direction, flags)
                classified, metadata = classify_transactions(transactions)

                # Validate
                validation = validate_transactions(
                    [t.__dict__ for t in classified]
                )

                # Convert to dict for JSON
                trans_dict = transactions_to_dict(classified)

                all_transactions.extend(trans_dict)
                tables_for_balance.append((table, columns, transactions))
                all_validation_results.append({
                    "table": f"{page}_{table_idx}",
                    "validation": {
                        "is_valid": validation.is_valid,
                        "quality_score": validation.quality_score,
                        "issues": validation.issues,
                        "warnings": validation.warnings,
                        "metadata": validation.metadata,
                    }
                })

        if not all_transactions:
            return {
                "error": "No valid transactions found in selected tables",
                "code": "no_transactions"
            }

        # --- Balance check: does the statement reconcile? ---
        # This is the core differentiator vs generic PDF-to-Excel tools.
        balance = check_multiple_tables(tables_for_balance)
        print(f"[balance] status={balance.status} diff={balance.difference} {balance.message}")

        # Overall quality
        overall_quality = sum(r["validation"]["quality_score"]
                            for r in all_validation_results) / len(all_validation_results) if all_validation_results else 0
        
        response = {
            "ok": True,
            "job_id": job_id,
            "fileName": job_data["filename"],
            "row_count": len(all_transactions),
            "col_count": 6,
            "quality_score": overall_quality,
            "transactions": all_transactions,
            "validation": all_validation_results,
            "balance_check": balance.to_dict(),
            "preview": [
                [
                    t.get("date", ""),
                    t.get("description", ""),
                    f"${t.get('amount', 0):.2f}",
                    t.get("direction", ""),
                    ", ".join(t.get("flags", [])),
                ]
                for t in all_transactions[:10]
            ],
        }

        # Save for download
        jid = str(uuid.uuid4())[:8]
        tmp_json = os.path.join(tempfile.gettempdir(), f"sheet_{jid}.json")
        with open(tmp_json, "w", encoding="utf-8") as f:
            json.dump(all_transactions, f)

        response["download_id"] = jid

        # The job cache held the extracted table data; now that the
        # transactions are processed we no longer need it.
        try:
            os.unlink(cache_path)
        except OSError:
            pass

        # Save result for public sharing
        result_id = auth.save_result(
            job_id=job_id,
            tables_data={
                "count": len(all_validation_results),
                "details": all_validation_results,
                "balance_check": balance.to_dict(),
            },
            transactions_data=all_transactions,
            quality_score=overall_quality,
            user_id=u["sub"] if u else None,
            ip=_client_ip(request),
            file_name=job_data["filename"]
        )
        response["result_url"] = f"/results/{result_id}"
        response["result_id"] = result_id
        
        return response
        
    except Exception as e:
        print(f"[convert_v2_process] Error: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e), "code": "processing_error"}


@app.get("/api/currencies/supported")
def supported_currencies():
    """Get list of supported currencies"""
    return {
        "currencies": [
            {"code": "USD", "symbol": "$", "name": "US Dollar"},
            {"code": "EUR", "symbol": "€", "name": "Euro"},
            {"code": "GBP", "symbol": "£", "name": "British Pound"},
            {"code": "CNY", "symbol": "¥", "name": "Chinese Yuan"},
            {"code": "JPY", "symbol": "¥", "name": "Japanese Yen"},
            {"code": "AUD", "symbol": "$", "name": "Australian Dollar"},
            {"code": "CAD", "symbol": "$", "name": "Canadian Dollar"},
            {"code": "CHF", "symbol": "CHF", "name": "Swiss Franc"},
            {"code": "INR", "symbol": "₹", "name": "Indian Rupee"},
            {"code": "SEK", "symbol": "kr", "name": "Swedish Krona"},
            {"code": "NZD", "symbol": "$", "name": "New Zealand Dollar"},
            {"code": "SGD", "symbol": "$", "name": "Singapore Dollar"},
            {"code": "HKD", "symbol": "$", "name": "Hong Kong Dollar"},
            {"code": "MXN", "symbol": "$", "name": "Mexican Peso"},
            {"code": "BRL", "symbol": "R$", "name": "Brazilian Real"},
        ]
    }


@app.get("/api/results/{result_id}")
def get_result(result_id: str):
    """Get public result for sharing. Returns transactions table + download links."""
    result = auth.get_result(result_id)
    
    if not result:
        return {
            "error": "Result not found or expired",
            "code": "not_found"
        }
    
    return {
        "ok": True,
        "result_id": result["result_id"],
        "file_name": result["file_name"],
        "quality_score": result["quality_score"],
        "quality_label": (
            "Excellent" if result["quality_score"] >= 85 else
            "Good" if result["quality_score"] >= 70 else
            "Fair" if result["quality_score"] >= 50 else
            "Poor"
        ),
        "transaction_count": result["transaction_count"],
        "transactions": result["transactions"],
        "balance_check": (result.get("tables") or {}).get("balance_check"),
        "created_at": result["created_at"],
        "view_count": result["view_count"],
        "download_csv_url": f"/api/download/results/{result_id}?fmt=csv",
        "download_xlsx_url": f"/api/download/results/{result_id}?fmt=xlsx",
    }


@app.get("/api/download/results/{result_id}")
def download_result(result_id: str, fmt: str = "xlsx"):
    """Download result as Excel or CSV file."""
    result = auth.get_result(result_id)
    
    if not result:
        return {"error": "Result not found or expired", "code": "not_found"}
    
    transactions = result["transactions"]
    file_name = result["file_name"]
    
    # Remove extension if present
    if "." in file_name:
        file_name = file_name.rsplit(".", 1)[0]
    
    try:
        if fmt.lower() == "csv":
            import csv
            import io

            # Prepare CSV
            buffer = io.StringIO()
            writer = csv.DictWriter(
                buffer,
                fieldnames=["date", "description", "amount", "direction", "flags"],
                extrasaction="ignore",
            )
            writer.writeheader()
            for t in transactions:
                row = {k: t.get(k, "") for k in writer.fieldnames}
                row["flags"] = ", ".join(t.get("flags", []))
                writer.writerow(row)

            response_content = buffer.getvalue()
            response_name = f"{file_name}.csv"
            media_type = "text/csv"

        else:  # xlsx
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            import io

            # Prepare Excel
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Transactions"

            # Header
            headers = ["Date", "Description", "Amount", "Direction", "Flags"]
            ws.append(headers)

            # Style header
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            # Data
            for trans in transactions:
                ws.append([
                    trans.get("date", ""),
                    trans.get("description", ""),
                    trans.get("amount", 0),
                    trans.get("direction", ""),
                    ", ".join(trans.get("flags", [])),
                ])

            # Adjust column widths
            ws.column_dimensions["A"].width = 12
            ws.column_dimensions["B"].width = 40
            ws.column_dimensions["C"].width = 14
            ws.column_dimensions["D"].width = 12
            ws.column_dimensions["E"].width = 20

            # --- Balance check sheet -------------------------------------
            # The reconciliation result travels with the file so the
            # bookkeeper can see the proof next to the data.
            bc = (result.get("tables") or {}).get("balance_check")
            if bc:
                ws2 = wb.create_sheet("Balance Check")
                title_font = Font(bold=True, size=12)
                ok_font = Font(bold=True, color="166534")
                bad_font = Font(bold=True, color="B91C1C")

                ws2.append(["Balance Check"])
                ws2["A1"].font = title_font
                ws2.append([])

                label = {
                    "verified": "BALANCE VERIFIED",
                    "mismatch": "BALANCE MISMATCH",
                    "unavailable": "BALANCE NOT AVAILABLE",
                }.get(bc.get("status", ""), bc.get("status", ""))
                ws2.append([label])
                ws2.cell(row=ws2.max_row, column=1).font = (
                    ok_font if bc.get("verified") else bad_font
                )
                ws2.append([])

                ws2.append(["Opening balance", bc.get("opening_balance")])
                ws2.append(["Total credits", bc.get("total_credits")])
                ws2.append(["Total debits", bc.get("total_debits")])
                ws2.append(["Expected closing", bc.get("expected_closing")])
                ws2.append(["Statement closing", bc.get("closing_balance")])
                ws2.append(["Difference", bc.get("difference")])
                ws2.append(["Transactions", bc.get("transaction_count")])
                ws2.append([])
                ws2.append([bc.get("message", "")])

                ws2.column_dimensions["A"].width = 24
                ws2.column_dimensions["B"].width = 52

            # Save to buffer
            buffer = io.BytesIO()
            wb.save(buffer)
            response_content = buffer.getvalue()
            response_name = f"{file_name}.xlsx"
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        
        return FileResponse(
            io.BytesIO(response_content.encode() if isinstance(response_content, str) else response_content),
            media_type=media_type,
            filename=response_name
        )
        
    except Exception as e:
        print(f"[download_result] Error: {e}")
        return {"error": str(e), "code": "download_error"}
