"use client";
import { useCallback, useEffect, useState } from "react";
import { trackEvent } from "@/lib/ga";

const API = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const GOOGLE_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "";
const FREE_LABEL = "Free trial · 5 pages total · no card";

type ConvertRes = {
  ok?: boolean;
  job_id?: string;
  fileName?: string;
  pages?: number;
  row_count?: number;
  col_count?: number;
  preview?: string[][];
  error?: string;
  code?: string;
};

const MAX_FILES = 30;
const MAX_FILE_MB = 50;

const BANKS = ["Chase", "Bank of America", "Wells Fargo", "Citibank", "Capital One", "HSBC", "Revolut", "Wise", "+ 50 more"];
const STEPS = [
  { n: "1", t: "Upload your PDFs", d: "Select one or many statements at once — each converts to its own Excel." },
  { n: "2", t: "We verify the totals", d: "Auto table extraction, then reconciled against the statement's own balances." },
  { n: "3", t: "Download Excel", d: "Preview free, download XLSX / CSV. Failed conversions never charged." },
];
const FAQS = [
  { q: "Is my bank file stored?", a: "No. Your file is only used for the conversion and never stored. Temp results expire automatically." },
  { q: "Which banks work?", a: "Chase, BofA, Wells Fargo, Citi, Capital One and 50+ more — any text-based PDF statement works." },
  { q: "What is free?", a: "5 pages total free trial, no card required. Need more? Starter is $12 for 600 pages." },
  { q: "What if parsing fails?", a: "Failed conversions are never charged against your free pages or paid balance." },
  { q: "What does the balance check actually do?", a: "We read the opening and closing balance from your statement and check that opening + money in − money out equals closing. If it matches, your sheet is arithmetically proven correct. If it doesn't, you get the exact difference instead of a silent error." },
];

const card: React.CSSProperties = { background: "#fff", border: "1px solid #e6ebf2", borderRadius: 20, boxShadow: "0 20px 60px -30px rgba(15,23,42,.25)" };
const inputStyle: React.CSSProperties = { border: "1px solid #e2e8f0", borderRadius: 10, padding: "11px 12px", fontSize: 14, outline: "none", width: "100%", boxSizing: "border-box" };
const btnPrimary: React.CSSProperties = { background: "#0f172a", color: "#fff", border: 0, borderRadius: 12, padding: "12px 22px", fontWeight: 800, fontSize: 15, cursor: "pointer" };
const btnGhost: React.CSSProperties = { background: "#f1f5f9", color: "#0f172a", border: "1px solid #e2e8f0", borderRadius: 12, padding: "12px 18px", fontWeight: 700, fontSize: 14, cursor: "pointer" };

type ToolOverride = {
  slug?: string;
  h1?: string;
  subtitle?: string;
  keywords?: string;
  features?: string[];
};

export default function Home(props: { toolOverride?: ToolOverride } = {}) {
  const tool = props.toolOverride;
  const [files, setFiles] = useState<File[]>([]);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [jobs, setJobs] = useState<ConvertRes[]>([]);
  const [progress, setProgress] = useState({ done: 0, total: 0 });
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [token, setToken] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [gReady, setGReady] = useState(false);
  const [quota, setQuota] = useState<{ pages_left: number; pages_used: number; max_pages: number } | null>(null);
  const [payMsg, setPayMsg] = useState("");

  // Phase 1 state
  const [step, setStep] = useState<"upload" | "select_mode" | "select_tables" | "review">("upload");
  const [detectedTables, setDetectedTables] = useState<any[]>([]);
  const [selectedTables, setSelectedTables] = useState<number[]>([]);
  const [processMode, setProcessMode] = useState<"independent" | "merge">("independent"); // NEW: processing mode
  const [currentJobId, setCurrentJobId] = useState<string>("");
  const [classifiedTransactions, setClassifiedTransactions] = useState<any[]>([]);
  const [qualityScore, setQualityScore] = useState(0);
  const [downloadId, setDownloadId] = useState<string>("");
  const [resultId, setResultId] = useState<string>("");  // NEW: for sharing
  const [shareUrl, setShareUrl] = useState("");
  const [copied, setCopied] = useState(false);
  // Balance check — the reconciliation proof that separates us from generic
  // PDF-to-Excel tools.
  const [balanceCheck, setBalanceCheck] = useState<any>(null);

  async function refreshQuota(t: string) {
    try {
      const r = await fetch(`${API}/api/quota`, t ? { headers: { Authorization: `Bearer ${t}` } } : {});
      const d = await r.json();
      if (typeof d.pages_left === "number" || typeof d.pages_used === "number") {
        setQuota({ pages_left: Number(d.pages_left ?? 0), pages_used: Number(d.pages_used ?? 0), max_pages: Number(d.max_pages ?? 0) });
      }
    } catch {}
  }

  useEffect(() => {
    try {
      const t = localStorage.getItem("sheethub_token") || "";
      setToken(t);
      refreshQuota(t);
      // payment return: /?purchase=xxx&status=success -> show + refresh
      const q = new URLSearchParams(window.location.search);
      if (q.get("purchase") && q.get("status") === "success") {
        setPayMsg("Payment successful! Pages are being added — refresh in a few seconds if balance hasn't updated.");
        if (t) setTimeout(() => refreshQuota(t), 3000);
        window.history.replaceState({}, "", "/");
      } else if (q.get("purchase")) {
        setPayMsg("Checkout finished. If pages haven't arrived, wait a minute then refresh.");
        window.history.replaceState({}, "", "/");
      }
    } catch {}
  }, []);

  useEffect(() => {
    if (!token) { setUserEmail(""); setQuota(null); refreshQuota(""); return; }
    fetch(`${API}/api/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.json())
      .then((d) => { if (d?.user?.email) setUserEmail(d.user.email); })
      .catch(() => {});
    refreshQuota(token);
  }, [token]);

  useEffect(() => {
    if (!GOOGLE_ID || token) return;
    let cancelled = false;
    const onGoogle = async (resp: { credential?: string }) => {
      if (!resp?.credential) return;
      setErr("");
      setAuthBusy(true);
      try {
        const r = await fetch(`${API}/api/auth/google`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ credential: resp.credential }),
        });
        const d = await r.json();
        if (d.error) { setErr(d.error); return; }
        localStorage.setItem("sheethub_token", d.token);
        setToken(d.token);
        if (d?.user?.email) setUserEmail(d.user.email);
        refreshQuota(d.token);
      } catch { setErr("Google sign-in failed, try email instead"); }
      finally { setAuthBusy(false); }
    };
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true; script.defer = true;
    script.onload = () => {
      if (cancelled) return;
      const google = (window as any).google;
      const el = document.getElementById("sheethub-google-btn");
      if (google?.accounts?.id && el) {
        el.innerHTML = "";
        google.accounts.id.initialize({ client_id: GOOGLE_ID, callback: onGoogle });
        // Google's button has a fixed pixel width, so it overflows the
        // card on narrow screens.  Measure the available space and clamp it
        // (Google only accepts values between 120 and 400).
        const avail = Math.floor(el.getBoundingClientRect().width) || 340;
        const width = Math.max(120, Math.min(340, avail));
        google.accounts.id.renderButton(el, { theme: "outline", size: "large", width, text: "continue_with", locale: "en_US" });
        setGReady(true);
      }
    };
    document.head.appendChild(script);
    return () => { cancelled = true; };
  }, [token]);

  async function doAuth(mode: "register" | "login") {
    setErr("");
    if (!email.includes("@") || pw.length < 8) {
      setErr(mode === "register" ? "Enter a valid email and password (8+ chars)." : "Enter your email and password.");
      return;
    }
    setAuthBusy(true);
    try {
      const r = await fetch(`${API}/api/${mode}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password: pw }),
      });
      const d = await r.json();
      if (d.error) { setErr(d.error); return; }
      localStorage.setItem("sheethub_token", d.token);
      setToken(d.token);
      if (d?.user?.email) setUserEmail(d.user.email);
      refreshQuota(d.token);
    } catch { setErr("Cannot reach server. Please try again."); }
    finally { setAuthBusy(false); }
  }

  function logout() {
    try { localStorage.removeItem("sheethub_token"); } catch {}
    setToken(""); setUserEmail(""); setQuota(null); refreshQuota("");
  }

  const pickFiles = useCallback((list: FileList | File[] | null | undefined) => {
    if (!list) return;
    setErr("");
    const incoming = Array.from(list as unknown as File[]);
    const pdfs = incoming.filter((f) => f.name.toLowerCase().endsWith(".pdf"));
    if (pdfs.length < incoming.length) setErr("Only PDF files are supported — non-PDF files were skipped.");
    const tooBig = pdfs.filter((f) => f.size > MAX_FILE_MB * 1024 * 1024);
    if (tooBig.length) {
      setErr(`Each file max ${MAX_FILE_MB}MB — skipped: ${tooBig.map((f) => f.name).join(", ").slice(0, 120)}`);
    }
    const valid = pdfs.filter((f) => f.size <= MAX_FILE_MB * 1024 * 1024);
    if (!valid.length) return;
    setFiles((prev) => {
      const names = new Set(prev.map((p) => p.name + "_" + p.size));
      const merged = [...prev];
      for (const f of valid) {
        if (merged.length >= MAX_FILES) break;
        const k = f.name + "_" + f.size;
        if (!names.has(k)) { merged.push(f); names.add(k); }
      }
      return merged;
    });
    setJobs([]);
  }, []);

  function removeFile(idx: number) {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  }

  // Phase 1: Detect tables
  async function detectTables() {
    if (!files.length || busy) return;
    setBusy(true);
    setErr("");

    const t = localStorage.getItem("sheethub_token") || token;
    const allTables = [];
    const allJobIds = [];
    
    // Process files sequentially
    for (let idx = 0; idx < files.length; idx++) {
      const f = files[idx];
      const fd = new FormData();
      fd.append("file", f);
      
      try {
        const r = await fetch(`${API}/api/convert/v2`, {
          method: "POST",
          headers: t ? { Authorization: `Bearer ${t}` } : {},
          body: fd,
        });
        const d = await r.json();

        if (d.error) {
          setErr(d.error + (d.code === "auth_required" ? " — sign in below to continue free." : ""));
          setBusy(false);
          return;
        }

        // Store tables with file reference
        const tablesWithFile = d.tables.map((table: any, ti: number) => ({
          ...table,
          file_index: idx,
          file_name: f.name,
          job_id: d.job_id,
          table_original_id: `${idx}_${ti}`
        }));
        
        allTables.push(...tablesWithFile);
        allJobIds.push(d.job_id);
      } catch (err) {
        setErr("Cannot reach server. Please try again.");
        setBusy(false);
        return;
      }
    }

    setDetectedTables(allTables);
    setSelectedTables(Array.from({length: allTables.length}, (_, i) => i));
    setCurrentJobId(allJobIds[0]); // Store first job_id for reference
    setStep("select_mode");  // Go to mode selection first
    setBusy(false);

  }
  // Phase 1: Process selected tables
  async function processSelectedTables() {
    if (!selectedTables.length || !currentJobId) return;

    setBusy(true);
    setErr("");

    const tableIndices = selectedTables.map(idx => {
      const t = detectedTables[idx];
      return [t.page_number, t.table_index];
    });

    const t = localStorage.getItem("sheethub_token") || token;

    try {
      const r = await fetch(`${API}/api/convert/v2/process`, {
        method: "POST",
        headers: t ? { Authorization: `Bearer ${t}` } : {},
        body: new URLSearchParams({
          job_id: currentJobId,
          table_indices: JSON.stringify(tableIndices),
        }),
      });
      const d = await r.json();

      if (d.error) {
        setErr(d.error);
        return;
      }

      setClassifiedTransactions(d.transactions);
      setQualityScore(d.quality_score);
      setDownloadId(d.download_id);
      setResultId(d.result_id || "");  // NEW: save result_id
      setBalanceCheck(d.balance_check || null);
      if (d.result_id) {
        setShareUrl(`${typeof window !== "undefined" ? window.location.origin : ""}/results/${d.result_id}`);
      }
      setStep("review");
      setJobs([d]);

      if (t) refreshQuota(t);
    } catch (err) {
      setErr("Failed to process tables");
    } finally {
      setBusy(false);
    }
  }

  // Legacy run function for backward compatibility
  async function run() {
    if (!files.length || busy) return;
    
    // 追踪：开始转换
    trackEvent('conversion_start', {
      tool_name: 'pdf_to_excel',
      file_count: files.length,
      source: 'organic',
    });
    
    setBusy(true); setErr(""); setJobs([]);
    setProgress({ done: 0, total: files.length });
    const out: ConvertRes[] = [];
    const t = localStorage.getItem("sheethub_token") || token;
    for (let i = 0; i < files.length; i++) {
      const f = files[i];
      const startTime = Date.now();
      try {
        const fd = new FormData();
        fd.append("file", f);
        const r = await fetch(`${API}/api/convert`, {
          method: "POST", headers: t ? { Authorization: `Bearer ${t}` } : {}, body: fd,
        });
        const duration = Date.now() - startTime;
        const d = await r.json();
        if (d.error) {
          // 追踪：失败
          trackEvent('conversion_failed', {
            error_code: d.code || 'unknown',
            error_msg: d.error.substring(0, 50),
            duration_ms: duration,
          });
          const msg = d.error + (d.code === "auth_required" ? " — sign in below to continue free." : "");
          if (d.code === "quota_exceeded" || d.code === "auth_required") {
            setErr(files.length > 1 ? `Stopped at file ${i + 1}/${files.length} (${f.name}): ${msg}` : msg);
            break;
          }
          out.push({ error: msg, fileName: f.name });
        } else {
          // 追踪：成功
          trackEvent('conversion_success', {
            job_id: d.job_id,
            file_size_kb: Math.round(f.size / 1024),
            duration_ms: duration,
            pages: d.pages || 0,
            row_count: d.row_count || 0,
          });
          out.push({ ...d, fileName: f.name });
        }
      } catch {
        const duration = Date.now() - startTime;
        trackEvent('conversion_failed', {
          error_code: 'network',
          duration_ms: duration,
        });
        out.push({ error: "Cannot reach server. Please try again.", fileName: f.name });
        break;
      }
      setProgress({ done: i + 1, total: files.length });
      setJobs([...out]);
    }
    setBusy(false);
    if (t) refreshQuota(t); else refreshQuota("");
  }

  const dl = (job: ConvertRes, fmt: string) => (job?.job_id ? `${API}/api/download/${job.job_id}?fmt=${fmt}` : "#");
  const dlNew = (fmt: string) => (downloadId ? `${API}/api/download/${downloadId}?fmt=${fmt}` : "#");

  return (
    <main>
      {payMsg && (
        <div style={{ maxWidth: 1120, margin: "16px auto 0", padding: "0 20px" }}>
          <div style={{ background: "#dcfce7", border: "1px solid #86efac", color: "#166534", borderRadius: 12, padding: "12px 16px", fontSize: 14, fontWeight: 600 }}>
            {payMsg} {quota ? <span>Current balance: {quota.pages_left} pages (used {quota.pages_used}/{quota.max_pages || "—"}).</span> : null}{" "}
            <a href="/pricing" style={{ color: "#166534", textDecoration: "underline" }}>View plans</a>
          </div>
        </div>
      )}
      {/* HERO */}
      <section style={{ background: "radial-gradient(1000px 420px at 20% -40px,#dbeafe 0%,transparent 60%),radial-gradient(900px 380px at 90% -30px,#e0f2fe 0%,transparent 55%),#f6f8fb" }}>
        <div className="sh-grid-hero" style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px 28px", display: "grid", gridTemplateColumns: "1.05fr .95fr", gap: 32, alignItems: "start" }}>
          <div>
            <div style={{ display: "inline-flex", alignItems: "center", gap: 8, background: "#fff", border: "1px solid #e2e8f0", borderRadius: 999, padding: "6px 14px", fontSize: 13, color: "#334155", fontWeight: 600 }}>
              <span style={{ width: 8, height: 8, borderRadius: 99, background: "#16a34a", display: "inline-block" }} />
              {FREE_LABEL}
            </div>
            <h1 style={{ fontSize: 52, lineHeight: 1.04, letterSpacing: -1.5, margin: "18px 0 14px", fontWeight: 900 }}>
              {tool?.h1 || "Bank statement"}<br />to <span style={{ background: "linear-gradient(90deg,#2563eb,#06b6d4)", WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent" }}>Excel in seconds</span>
            </h1>
            <p style={{ color: "#475569", fontSize: 17, lineHeight: 1.6, margin: "0 0 18px", maxWidth: 520 }}>
              {tool?.subtitle || "Upload a PDF you own. Preview the table instantly, download clean XLSX / CSV.\nWorks with Chase, Bank of America, Wells Fargo, Citibank + 50 more banks."}
            </p>
            <div style={{ display: "flex", gap: 18, flexWrap: "wrap", fontSize: 13.5, color: "#166534", fontWeight: 600 }}>
              {tool?.features ? (
                tool.features.map((f, i) => <span key={i}>{f}</span>)
              ) : (
                <>
                  <span>✓ Balance-verified against statement totals</span>
                  <span>✓ File never stored</span>
                  <span>✓ Failed conversions never charged</span>
                </>
              )}
            </div>
            <div style={{ display: "flex", gap: 28, marginTop: 26 }}>
              {[["5", "free pages total"], ["50+", "banks supported"], ["XLSX", "+ CSV export"]].map(([a, b]) => (
                <div key={b}><div style={{ fontSize: 26, fontWeight: 900 }}>{a}</div><div style={{ fontSize: 12.5, color: "#64748b" }}>{b}</div></div>
              ))}
            </div>
          </div>

          {/* CONVERTER CARD */}
          <div style={{ ...card, padding: 22 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <b style={{ fontSize: 16 }}>Convert your PDFs</b>
              <span style={{ fontSize: 12, color: token ? "#166534" : "#64748b", background: token ? "#dcfce7" : "#f1f5f9", borderRadius: 999, padding: "4px 10px", fontWeight: 700 }}>
                {token ? `● Signed in${userEmail ? ` · ${userEmail}` : ""}` : "○ Guest preview"}
              </span>
            </div>
            <div style={{ fontSize: 13, color: quota && quota.pages_left <= 0 ? "#b91c1c" : "#334155", background: "#f8fafc", border: "1px solid #eef2f7", borderRadius: 10, padding: "8px 12px", marginBottom: 12 }}>
              {quota ? (
                token ? (
                  <>Balance: <b>{quota.pages_left} pages left</b> <span style={{ color: "#64748b" }}>(used {quota.pages_used}/{quota.max_pages || "—"})</span> <a href="/pricing" style={{ color: "#2563eb", fontWeight: 700, marginLeft: 6 }}>Buy more →</a></>
                ) : (
                  <>Guest trial: <b>{Math.max(0, (quota.max_pages || 2) - quota.pages_used)} of {quota.max_pages || 2} pages left</b> <span style={{ color: "#64748b" }}>— sign in below for 5 total</span></>
                )
              ) : (
                <>Free trial · 5 pages total · no card</>
              )}
            </div>

            {/* UPLOAD STEP */}
            {step === "upload" && (
              <>
                <div
                  onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
                  onDragLeave={() => setDrag(false)}
                  onDrop={(e) => { e.preventDefault(); setDrag(false); pickFiles(e.dataTransfer.files); }}
                  onClick={() => document.getElementById("pdf-input")?.click()}
                  style={{ border: `2px dashed ${drag ? "#2563eb" : "#cbd5e1"}`, borderRadius: 14, padding: "28px 18px", textAlign: "center", background: drag ? "#eff6ff" : "#f8fafc", cursor: "pointer" }}
                >
                  <div style={{ fontSize: 30 }}>📄</div>
                  <div style={{ fontWeight: 800, marginTop: 6 }}>{files.length ? `${files.length} PDF${files.length > 1 ? "s" : ""} selected` : "Drop PDFs here or click to browse"}</div>
                  <div style={{ fontSize: 12.5, color: "#64748b", marginTop: 4 }}>
                    Multi-select supported · up to {MAX_FILES} files · {MAX_FILE_MB}MB each · one Excel per file
                  </div>
                  <input id="pdf-input" type="file" accept=".pdf" multiple style={{ display: "none" }} onChange={(e) => { pickFiles(e.target.files); e.target.value = ""; }} />
                </div>
                {files.length > 0 && (
                  <div style={{ marginTop: 10, display: "grid", gap: 6, maxHeight: 160, overflow: "auto" }}>
                    {files.map((f, i) => (
                      <div key={f.name + "_" + f.size + "_" + i} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12.5, background: "#f8fafc", border: "1px solid #eef2f7", borderRadius: 8, padding: "6px 10px" }}>
                        <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 260 }}>📄 {f.name} <span style={{ color: "#94a3b8" }}>({(f.size / 1024).toFixed(0)} KB)</span></span>
                        {!busy && <button onClick={(e) => { e.stopPropagation(); removeFile(i); }} style={{ ...btnGhost, padding: "4px 10px", fontSize: 12 }}>✕</button>}
                      </div>
                    ))}
                    {!busy && <button onClick={() => { setFiles([]); setJobs([]); }} style={{ fontSize: 12, color: "#64748b", background: "none", border: 0, cursor: "pointer", textAlign: "left" }}>Clear all</button>}
                  </div>
                )}
                <button onClick={detectTables} disabled={busy || !files.length} style={{ ...btnPrimary, width: "100%", marginTop: 14, opacity: busy || !files.length ? 0.55 : 1 }}>
                  {busy ? "Detecting tables…" : "Detect Tables →"}
                </button>
                {err && <p style={{ color: "#b91c1c", background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 10, padding: "10px 12px", fontSize: 13.5, marginTop: 10 }}>{err}</p>}
              </>
            )}

            {/* MODE SELECTION STEP */}
            {step === "select_mode" && (
              <>
                <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 20, color: "#0f172a" }}>🎯 Choose processing mode</div>
                
                <div style={{ display: "grid", gap: 12, marginBottom: 20 }}>
                  {/* Independent Mode */}
                  <div
                    onClick={() => { setProcessMode("independent"); setStep("select_tables"); }}
                    style={{
                      padding: 16,
                      border: processMode === "independent" ? "2px solid #2563eb" : "1px solid #e2e8f0",
                      borderRadius: 12,
                      background: processMode === "independent" ? "#eff6ff" : "#f8fafc",
                      cursor: "pointer",
                      transition: "all 0.2s",
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                      <input type="radio" checked={processMode === "independent"} onChange={() => {}} style={{ cursor: "pointer" }} />
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14, color: "#0f172a" }}>📄 Independent Processing (Recommended)</div>
                        <div style={{ fontSize: 13, color: "#64748b", marginTop: 4 }}>Each PDF → separate Excel file. {files.length} file{files.length !== 1 ? "s" : ""} = {files.length} result{files.length !== 1 ? "s" : ""}</div>
                      </div>
                    </div>
                  </div>
                  
                  {/* Merge Mode */}
                  <div
                    onClick={() => { setProcessMode("merge"); setStep("select_tables"); }}
                    style={{
                      padding: 16,
                      border: processMode === "merge" ? "2px solid #2563eb" : "1px solid #e2e8f0",
                      borderRadius: 12,
                      background: processMode === "merge" ? "#eff6ff" : "#f8fafc",
                      cursor: "pointer",
                      transition: "all 0.2s",
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                      <input type="radio" checked={processMode === "merge"} onChange={() => {}} style={{ cursor: "pointer" }} />
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14, color: "#0f172a" }}>🔀 Merge Processing (Advanced)</div>
                        <div style={{ fontSize: 13, color: "#64748b", marginTop: 4 }}>All tables merged → 1 Excel. All transactions combined & classified together</div>
                      </div>
                    </div>
                  </div>
                </div>
              </>
            )}

            {/* TABLE SELECTION STEP */}
            {step === "select_tables" && (
              <>
                <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 12, color: "#0f172a" }}>📊 {detectedTables.length} table{detectedTables.length !== 1 ? "s" : ""} detected</div>
                
                <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 10, maxHeight: 220, overflow: "auto", marginBottom: 12 }}>
                  {detectedTables.map((table, idx) => (
                    <div
                      key={idx}
                      onClick={() => {
                        if (selectedTables.includes(idx)) {
                          setSelectedTables(selectedTables.filter(i => i !== idx));
                        } else {
                          setSelectedTables([...selectedTables, idx]);
                        }
                      }}
                      style={{
                        border: selectedTables.includes(idx) ? "2px solid #2563eb" : "1px solid #e2e8f0",
                        borderRadius: 10,
                        padding: 12,
                        cursor: "pointer",
                        background: selectedTables.includes(idx) ? "#eff6ff" : "#f9fafb",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                        <div style={{ fontSize: 12, fontWeight: 600, color: "#64748b" }}>Page {table.page_number}, Table {table.table_index + 1}</div>
                        <input
                          type="checkbox"
                          checked={selectedTables.includes(idx)}
                          onChange={() => {}}
                          style={{ cursor: "pointer" }}
                        />
                      </div>
                      <div style={{ fontSize: 11, color: "#94a3b8" }}>{table.rows} rows × {table.cols} columns</div>
                    </div>
                  ))}
                </div>

                <div style={{ display: "flex", gap: 10 }}>
                  <button onClick={() => { setStep("upload"); setDetectedTables([]); setSelectedTables([]); }} disabled={busy} style={{ ...btnGhost, flex: 1 }}>← Back</button>
                  <button onClick={processSelectedTables} disabled={busy || !selectedTables.length} style={{ ...btnPrimary, flex: 1, opacity: busy || !selectedTables.length ? 0.55 : 1 }}>
                    {busy ? "Processing…" : "Extract & Classify →"}
                  </button>
                </div>
                {err && <p style={{ color: "#b91c1c", background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 10, padding: "10px 12px", fontSize: 13.5, marginTop: 10 }}>{err}</p>}
              </>
            )}

            {/* REVIEW STEP */}
            {step === "review" && (
              <>
                {/* Balance Check — the reconciliation proof */}
                {balanceCheck && (
                  <div style={{
                    background: balanceCheck.verified ? "#f0fdf4" : balanceCheck.status === "mismatch" ? "#fef2f2" : "#f8fafc",
                    border: `1px solid ${balanceCheck.verified ? "#86efac" : balanceCheck.status === "mismatch" ? "#fecaca" : "#e2e8f0"}`,
                    borderRadius: 12,
                    padding: "14px 16px",
                    marginBottom: 12,
                  }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 9, marginBottom: balanceCheck.verified || balanceCheck.status === "mismatch" ? 10 : 4 }}>
                      <span style={{ fontSize: 17 }}>{balanceCheck.verified ? "✅" : balanceCheck.status === "mismatch" ? "⚠️" : "ℹ️"}</span>
                      <span style={{ fontSize: 14, fontWeight: 800, color: balanceCheck.verified ? "#166534" : balanceCheck.status === "mismatch" ? "#b91c1c" : "#475569" }}>
                        {balanceCheck.verified ? "Balance verified" : balanceCheck.status === "mismatch" ? "Balance mismatch" : "Balance check unavailable"}
                      </span>
                    </div>
                    <p style={{ margin: "0 0 10px", fontSize: 12.5, color: "#475569", lineHeight: 1.5 }}>
                      {balanceCheck.message}
                    </p>
                    {balanceCheck.opening_balance != null && (
                      <div className="sh-auto-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(96px, 1fr))", gap: 8, fontSize: 11.5 }}>
                        {[
                          ["Opening", balanceCheck.opening_balance],
                          ["Credits", balanceCheck.total_credits],
                          ["Debits", balanceCheck.total_debits],
                          ["Expected close", balanceCheck.expected_closing],
                          ["Statement close", balanceCheck.closing_balance],
                          ["Difference", balanceCheck.difference],
                        ].map(([label, val]) => (
                          <div key={String(label)} style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 8, padding: "6px 8px" }}>
                            <div style={{ color: "#64748b", fontSize: 10, marginBottom: 2 }}>{label}</div>
                            <div style={{
                              fontWeight: 700,
                              color: label === "Difference"
                                ? (val != null && Math.abs(Number(val)) > 0.02 ? "#b91c1c" : "#166534")
                                : "#0f172a",
                            }}>
                              {val == null ? "—" : `$${Number(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Quality Score */}
                <div style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 12, padding: "12px 16px", marginBottom: 12 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                    <div style={{
                      width: 50,
                      height: 50,
                      borderRadius: "50%",
                      background: qualityScore >= 70 ? "#10b981" : qualityScore >= 50 ? "#f59e0b" : "#ef4444",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 20,
                      fontWeight: 900,
                      color: "#fff"
                    }}>
                      {Math.round(qualityScore)}
                    </div>
                    <div>
                      <div style={{ fontSize: 14, fontWeight: 700, color: "#0f172a" }}>Data Quality</div>
                      <div style={{ fontSize: 12, color: "#64748b" }}>{classifiedTransactions.length} transactions</div>
                    </div>
                  </div>
                </div>

                {/* Transactions Table */}
                <div style={{ overflowX: "auto", marginBottom: 12, maxHeight: 300, overflowY: "auto", border: "1px solid #e2e8f0", borderRadius: 10 }}>
                  <table style={{ fontSize: 11, borderCollapse: "collapse", width: "100%" }}>
                    <thead>
                      <tr style={{ background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
                        <th style={{ padding: "8px", textAlign: "left", fontWeight: 600 }}>Date</th>
                        <th style={{ padding: "8px", textAlign: "left", fontWeight: 600 }}>Description</th>
                        <th style={{ padding: "8px", textAlign: "right", fontWeight: 600 }}>Amount</th>
                        <th style={{ padding: "8px", textAlign: "left", fontWeight: 600 }}>Direction</th>
                        <th style={{ padding: "8px", textAlign: "left", fontWeight: 600 }}>Flags</th>
                      </tr>
                    </thead>
                    <tbody>
                      {classifiedTransactions.slice(0, 10).map((trans, idx) => (
                        <tr key={idx} style={{ borderBottom: "1px solid #f1f5f9", background: trans.flags?.length > 0 ? "#fffbeb" : "transparent" }}>
                          <td style={{ padding: "8px", color: "#334155" }}>{trans.date}</td>
                          <td style={{ padding: "8px", color: "#334155", maxWidth: 100, overflow: "hidden", textOverflow: "ellipsis" }}>{trans.description}</td>
                          <td style={{ padding: "8px", textAlign: "right", color: trans.amount > 0 ? "#10b981" : "#ef4444", fontWeight: 600 }}>
                            ${Math.abs(trans.amount).toFixed(2)}
                          </td>
                          <td style={{ padding: "8px", fontSize: 10 }}>
                            <span style={{
                              background: trans.direction === "income" ? "#dcfce7" : "#fee2e2",
                              color: trans.direction === "income" ? "#166534" : "#991b1b",
                              padding: "2px 6px", borderRadius: 3, fontWeight: 600,
                            }}>{trans.direction}</span>
                          </td>
                          <td style={{ padding: "8px", fontSize: 10, color: "#92400e" }}>
                            {(trans.flags || []).join(", ")}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Download Buttons */}
                <div className="sh-grid-2col" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
                  <a href={dlNew("xlsx")}><button style={{ ...btnPrimary, width: "100%" }}>⬇ XLSX</button></a>
                  <a href={dlNew("csv")}><button style={{ ...btnGhost, width: "100%" }}>⬇ CSV</button></a>
                </div>

                {/* Share Button */}
                {shareUrl && (
                  <div className="sh-grid-2col" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
                    <button
                      onClick={() => {
                        navigator.clipboard.writeText(shareUrl);
                        setCopied(true);
                        setTimeout(() => setCopied(false), 2000);
                      }}
                      style={{ ...btnPrimary, width: "100%", background: copied ? "#10b981" : "#0f172a" }}
                    >
                      {copied ? "✓ Copied!" : "📋 Copy Link"}
                    </button>
                    <a href={shareUrl} target="_blank" rel="noopener noreferrer">
                      <button style={{ ...btnGhost, width: "100%" }}>🔗 View Full Results</button>
                    </a>
                  </div>
                )}

                <button onClick={() => { setStep("upload"); setFiles([]); setDetectedTables([]); setClassifiedTransactions([]); }} style={{ ...btnGhost, width: "100%" }}>
                  ↻ Convert Another
                </button>
              </>
            )}
          </div>
        </div>

        <div id="banks" style={{ maxWidth: 1120, margin: "0 auto", padding: "0 20px 34px", display: "flex", gap: 8, flexWrap: "wrap", scrollMarginTop: 80 }}>
          {BANKS.map((b) => (
            <span key={b} style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 999, padding: "6px 14px", fontSize: 13, color: "#334155", fontWeight: 600 }}>{b}</span>
          ))}
        </div>
      </section>

      {/* AUTH + HOW */}
      <section className="sh-grid-2col" style={{ maxWidth: 1120, margin: "0 auto", padding: "36px 20px 0", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, alignItems: "stretch" }}>
        <div style={{ ...card, padding: 24 }} id="account">
          <h3 style={{ margin: "0 0 6px", fontSize: 20 }}>{token ? "You're signed in 🎉" : "Get your free pages"}</h3>
          <p style={{ margin: "0 0 14px", color: "#64748b", fontSize: 13.5 }}>
            {token ? `Free quota is applied automatically${userEmail ? ` to ${userEmail}` : ""}.` : "One-click Google sign-in, or email + password. Free trial: 5 pages total, no card."}
          </p>
          {!token ? (
            <div>
              {GOOGLE_ID ? (
                <>
                  <div id="sheethub-google-btn" style={{ display: "flex", justifyContent: "flex-start", minHeight: 44 }} />
                  {!gReady && <p style={{ fontSize: 13, color: "#64748b" }}>Loading Google sign-in…</p>}
                  <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12, color: "#94a3b8", margin: "12px 0" }}>
                    <span style={{ flex: 1, height: 1, background: "#e2e8f0" }} /> or with email <span style={{ flex: 1, height: 1, background: "#e2e8f0" }} />
                  </div>
                </>
              ) : null}
              <div style={{ display: "grid", gap: 10 }}>
                <input style={inputStyle} placeholder="you@company.com" value={email} onChange={(e) => setEmail(e.target.value)} />
                <input style={inputStyle} placeholder="Password (8+ chars)" type="password" value={pw} onChange={(e) => setPw(e.target.value)} />
                <div style={{ display: "flex", gap: 10 }}>
                  <button onClick={() => doAuth("register")} disabled={authBusy} style={{ ...btnPrimary, flex: 1, opacity: authBusy ? 0.6 : 1 }}>Sign up free</button>
                  <button onClick={() => doAuth("login")} disabled={authBusy} style={{ ...btnGhost, flex: 1 }}>Log in</button>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
              <span style={{ fontSize: 13.5, color: "#166534", background: "#dcfce7", borderRadius: 10, padding: "8px 12px", fontWeight: 700 }}>✓ Signed in{userEmail ? ` as ${userEmail}` : ""}</span>
              <button onClick={logout} style={btnGhost}>Sign out</button>
            </div>
          )}
        </div>
        <div style={{ ...card, padding: 24 }} id="how">
          <h3 style={{ margin: "0 0 12px", fontSize: 20 }}>How it works</h3>
          <div style={{ display: "grid", gap: 12 }}>
            {STEPS.map((s) => (
              <div key={s.n} style={{ display: "flex", gap: 12 }}>
                <div style={{ width: 30, height: 30, borderRadius: 99, background: "#0f172a", color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, flexShrink: 0 }}>{s.n}</div>
                <div><b style={{ fontSize: 14.5 }}>{s.t}</b><div style={{ fontSize: 13.5, color: "#64748b", marginTop: 2 }}>{s.d}</div></div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* SOCIAL PROOF */}
      <section style={{ maxWidth: 1120, margin: "0 auto", padding: "32px 20px 0" }}>
        <div style={{ ...card, padding: 24 }}>
          <h3 style={{ margin: "0 0 6px", fontSize: 20 }}>Why accountants switch to SheetHub</h3>
          <p style={{ margin: "0 0 18px", fontSize: 13.5, color: "#64748b" }}>
            Generic PDF converters extract a table. They do not prove the table is correct.
          </p>

          {/*
            minmax(210px, ...) would not collapse on narrow screens: the
            minimum track width was larger than the space available inside
            the padded card, so the grid stayed one column and overflowed.
            A 150px minimum lets it collapse to a single column cleanly.
          */}
          <div className="sh-social-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 14 }}>
            {[
              {
                icon: "✅",
                title: "Balance-verified output",
                body: "Every file is reconciled against the statement's own opening and closing balances. If the numbers do not add up, you are told before you open the spreadsheet.",
              },
              {
                icon: "🏦",
                title: "Debit/Credit handled properly",
                body: "Statements that split money in and out into two columns are read the way a bookkeeper reads them — every transaction keeps its true direction.",
              },
              {
                icon: "🔒",
                title: "Your file never stays",
                body: "Uploads are processed in memory for the conversion only. Nothing is written to disk for you to worry about, and results expire on their own.",
              },
              {
                icon: "⚡",
                title: "Free trial, no card",
                body: "Five pages to prove it works on your own statements. Failed conversions are never charged against your free pages.",
              },
            ].map((f) => (
              <div key={f.title} style={{ border: "1px solid #e6ebf2", borderRadius: 14, padding: "16px 16px 14px", background: "#fbfdff" }}>
                <div style={{ fontSize: 20, marginBottom: 8 }}>{f.icon}</div>
                <div style={{ fontSize: 14.5, fontWeight: 800, marginBottom: 5 }}>{f.title}</div>
                <div style={{ fontSize: 13, color: "#64748b", lineHeight: 1.6 }}>{f.body}</div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 18, paddingTop: 16, borderTop: "1px solid #eef2f7", display: "flex", flexWrap: "wrap", gap: 26 }}>
            {[
              ["50+", "banks supported"],
              ["0", "files stored after conversion"],
              ["$12", "for 600 pages, one time"],
              ["24 h", "result link lifetime"],
            ].map(([a, b]) => (
              <div key={b}>
                <div style={{ fontSize: 22, fontWeight: 900 }}>{a}</div>
                <div style={{ fontSize: 12.5, color: "#64748b" }}>{b}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* PRICING TEASER */}
      <section style={{ maxWidth: 1120, margin: "0 auto", padding: "24px 20px 0" }}>
        <div style={{ ...card, padding: 24, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16, flexWrap: "wrap", background: "linear-gradient(180deg,#0f172a,#1e293b)", color: "#fff", border: "none" }}>
          <div>
            <div style={{ fontSize: 20, fontWeight: 900 }}>Converting statements every month?</div>
            <div style={{ color: "#cbd5e1", fontSize: 13.5, marginTop: 4 }}>Starter $12 · 600 pages · Bookkeeper $29 · 2500 pages · Lifetime $99 · 4000 pages</div>
          </div>
          <a href="/pricing"><button style={{ background: "#fff", color: "#0f172a", border: 0, borderRadius: 12, padding: "12px 22px", fontWeight: 900, cursor: "pointer" }}>See pricing →</button></a>
        </div>
      </section>

      {/* FAQ */}
      <section className="sh-grid-2col" style={{ maxWidth: 1120, margin: "0 auto", padding: "24px 20px 0", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }} id="faq">
        {FAQS.map((f) => (
          <div key={f.q} style={{ ...card, padding: 20 }}>
            <b style={{ fontSize: 14.5 }}>{f.q}</b>
            <div style={{ fontSize: 13.5, color: "#64748b", marginTop: 6, lineHeight: 1.6 }}>{f.a}</div>
          </div>
        ))}
      </section>

      {/*
        Responsive overrides live in layout.tsx (site-wide <style> block).

        History: this used to be
          @media (max-width:900px){ section div[style*="gridTemplateColumns"]{...} }
        which never matched anything — React serialises the inline style
        `gridTemplateColumns` as `grid-template-columns`, so the attribute
        selector matched zero elements and the mobile layout was broken
        site-wide.  It now lives in layout.tsx with explicit classes.
      */}
    </main>
  );
}
