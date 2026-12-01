"use client";
import { useEffect, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
const GOOGLE_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "";

const PLANS = [
  { id: "starter", name: "Starter", price: "$12", unit: "600 pages · one-time", desc: "For a few statements. Pages never expire. Failed conversions never charged." },
  { id: "pro", name: "Bookkeeper", price: "$29", unit: "2500 pages · one-time", desc: "For monthly closings. QBO + Xero ready tables, multi-statement. Never expires.", popular: true },
  { id: "lifetime", name: "Lifetime", price: "$99", unit: "4000 pages · pay once", desc: "For firms and high volume. Priority parsing, all banks. Never expires." },
];

const card: React.CSSProperties = { background: "#fff", border: "1px solid #e6ebf2", borderRadius: 20, boxShadow: "0 20px 60px -30px rgba(15,23,42,.25)" };
const inputStyle: React.CSSProperties = { border: "1px solid #e2e8f0", borderRadius: 10, padding: "11px 12px", fontSize: 14, outline: "none", width: "100%", boxSizing: "border-box" };
const btnPrimary: React.CSSProperties = { background: "#0f172a", color: "#fff", border: 0, borderRadius: 12, padding: "12px 18px", fontWeight: 800, fontSize: 15, cursor: "pointer" };
const btnGhost: React.CSSProperties = { background: "#f1f5f9", color: "#0f172a", border: "1px solid #e2e8f0", borderRadius: 12, padding: "12px 18px", fontWeight: 700, fontSize: 14, cursor: "pointer" };

export default function Pricing() {
  const [msg, setMsg] = useState("");
  const [token, setToken] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [buyId, setBuyId] = useState("");
  const [gReady, setGReady] = useState(false);

  useEffect(() => {
    try { setToken(localStorage.getItem("sheethub_token") || ""); } catch {}
  }, []);

  useEffect(() => {
    if (!token) { setUserEmail(""); return; }
    fetch(`${API}/api/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.json())
      .then((d) => { if (d?.user?.email) setUserEmail(d.user.email); })
      .catch(() => {});
  }, [token]);

  // Google button inside pricing login card
  useEffect(() => {
    if (!GOOGLE_ID || token) return;
    let cancelled = false;
    const onGoogle = async (resp: { credential?: string }) => {
      if (!resp?.credential) return;
      setMsg("");
      setAuthBusy(true);
      try {
        const r = await fetch(`${API}/api/auth/google`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ credential: resp.credential }),
        });
        const d = await r.json();
        if (d.error) { setMsg(d.error); return; }
        localStorage.setItem("sheethub_token", d.token);
        setToken(d.token);
        if (d?.user?.email) setUserEmail(d.user.email);
        setMsg("Signed in — click Buy again to check out.");
      } catch { setMsg("Google sign-in failed, try email instead."); }
      finally { setAuthBusy(false); }
    };
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true; script.defer = true;
    script.onload = () => {
      if (cancelled) return;
      const google = (window as any).google;
      const el = document.getElementById("pricing-google-btn");
      if (google?.accounts?.id && el) {
        el.innerHTML = "";
        google.accounts.id.initialize({ client_id: GOOGLE_ID, callback: onGoogle });
        google.accounts.id.renderButton(el, { theme: "outline", size: "large", width: 320, text: "continue_with", locale: "en_US" });
        setGReady(true);
      }
    };
    document.head.appendChild(script);
    return () => { cancelled = true; };
  }, [token]);

  async function doAuth(mode: "register" | "login") {
    setMsg("");
    if (!email.includes("@") || pw.length < 8) {
      setMsg(mode === "register" ? "Enter a valid email and password (8+ chars)." : "Enter your email and password.");
      return;
    }
    setAuthBusy(true);
    try {
      const r = await fetch(`${API}/api/${mode}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password: pw }),
      });
      const d = await r.json();
      if (d.error) { setMsg(d.error); return; }
      localStorage.setItem("sheethub_token", d.token);
      setToken(d.token);
      if (d?.user?.email) setUserEmail(d.user.email);
      setMsg("Signed in — click Buy again to check out.");
    } catch { setMsg("Cannot reach server. Please try again."); }
    finally { setAuthBusy(false); }
  }

  function logout() {
    try { localStorage.removeItem("sheethub_token"); } catch {}
    setToken(""); setUserEmail(""); setMsg("");
  }

  function needLogin() {
    setMsg("Please sign in first — it takes 10 seconds, then click Buy again.");
    document.getElementById("pricing-account")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  async function buy(id: string) {
    const t = localStorage.getItem("sheethub_token") || token;
    if (!t) { needLogin(); return; }
    setMsg(""); setBuyId(id);
    try {
      const r = await fetch(`${API}/api/purchase`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${t}` },
        body: JSON.stringify({ product: id, pages: 0 }),
      });
      const d = await r.json();
      if (d.error) {
        // token expired etc -> force re-login
        if (/sign in/i.test(d.error)) { setToken(""); try { localStorage.removeItem("sheethub_token"); } catch {} needLogin(); return; }
        setMsg(d.error); return;
      }
      const c = await fetch(`${API}/api/checkout/${d.purchase_id}`, { headers: { Authorization: `Bearer ${t}` } });
      const cd = await c.json();
      if (cd.redirect) window.location.href = cd.redirect;
      else setMsg(cd.error || "Checkout not ready yet. Please try again.");
    } catch { setMsg("Cannot reach server. Please try again."); }
    finally { setBuyId(""); }
  }

  return (
    <main style={{ maxWidth: 1120, margin: "0 auto", padding: "40px 20px 32px" }}>
      <h1 style={{ fontSize: 38, letterSpacing: -1, margin: "0 0 8px" }}>Pricing — pay per page, not per seat</h1>
      <p style={{ color: "#475569", margin: "0 0 20px" }}>
        One-time payments. Pages never expire. Failed conversions never charged.{" "}
        {token ? <span style={{ color: "#166534", fontWeight: 700 }}>Signed in{userEmail ? ` as ${userEmail}` : ""}</span> : <span style={{ color: "#b45309", fontWeight: 700 }}>Sign in below, then Buy.</span>}
      </p>

      <div className="sh-plans-grid" style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 16 }}>
        {PLANS.map((p) => (
          <div key={p.id} style={{ ...card, padding: 24, position: "relative", borderColor: (p as any).popular ? "#0f172a" : "#e6ebf2" }}>
            {(p as any).popular && (
              <span style={{ position: "absolute", top: -12, left: 20, background: "#0f172a", color: "#fff", fontSize: 12, fontWeight: 800, borderRadius: 999, padding: "4px 12px" }}>MOST POPULAR</span>
            )}
            <h3 style={{ margin: "0 0 4px" }}>{p.name}</h3>
            <p style={{ fontSize: 32, fontWeight: 900, margin: "4px 0" }}>{p.price}</p>
            <p style={{ fontSize: 13, fontWeight: 700, color: "#2563eb", margin: "0 0 8px" }}>{p.unit}</p>
            <p style={{ fontSize: 13.5, color: "#475569", lineHeight: 1.6, minHeight: 66 }}>{p.desc}</p>
            <button onClick={() => buy(p.id)} disabled={!!buyId} style={{ ...btnPrimary, width: "100%", opacity: buyId ? 0.6 : 1 }}>
              {buyId === p.id ? "Creating checkout…" : token ? `Buy ${p.name} →` : `Sign in & Buy ${p.name}`}
            </button>
          </div>
        ))}
      </div>

      {msg && (
        <p style={{ marginTop: 16, background: "#fffbeb", border: "1px solid #fde68a", color: "#92400e", borderRadius: 12, padding: "12px 16px", fontSize: 14 }}>{msg}</p>
      )}

      <div id="pricing-account" className="sh-grid-2col" style={{ ...card, padding: 24, marginTop: 24, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, scrollMarginTop: 80 }}>
        <div>
          <h3 style={{ margin: "0 0 6px" }}>{token ? "You're signed in 🎉" : "Step 1 — sign in (10 seconds)"}</h3>
          <p style={{ margin: "0 0 14px", color: "#64748b", fontSize: 13.5 }}>
            {token ? `Checkout will use ${userEmail || "your account"}. Click any Buy above.` : "One-click Google, or email + password. Then click Buy — no need to go back home."}
          </p>
          {!token ? (
            <div>
              {GOOGLE_ID ? (
                <>
                  <div id="pricing-google-btn" style={{ display: "flex", justifyContent: "flex-start", minHeight: 44 }} />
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
        <div style={{ background: "#f8fafc", border: "1px solid #eef2f7", borderRadius: 14, padding: 18, fontSize: 13.5, color: "#475569", lineHeight: 1.7 }}>
          <b style={{ color: "#0f172a" }}>How buying works</b>
          <div style={{ marginTop: 8 }}>1. Sign in here (Google or email)</div>
          <div>2. Click Buy — we open Dodo secure checkout</div>
          <div>3. Pay with card in Dodo secure checkout</div>
          <div>4. Auto redirect back, pages added instantly</div>
        </div>
      </div>

      <p style={{ fontSize: 13, color: "#94a3b8", marginTop: 16 }}><a href="/" style={{ color: "#2563eb" }}>← Back home</a> · No login on homepage needed for guest preview (2 pages total).</p>
      {/*
        Responsive overrides live in layout.tsx (site-wide <style> block).
        The old rule matched `div[style*="repeat(3"]`, which never matched:
        React serialises `gridTemplateColumns: "repeat(3,1fr)"` into
        `grid-template-columns: repeat(3,1fr)`, so the attribute selector
        was looking for a string that does not exist in the DOM.
      */}
    </main>
  );
}
