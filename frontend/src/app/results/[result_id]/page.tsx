"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

const API = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");

type BalanceCheckData = {
  status?: string;
  verified?: boolean;
  opening_balance?: number | null;
  closing_balance?: number | null;
  expected_closing?: number | null;
  total_credits?: number;
  total_debits?: number;
  difference?: number | null;
  transaction_count?: number;
  message?: string;
};

type ResultData = {
  ok?: boolean;
  result_id?: string;
  file_name?: string;
  quality_score?: number;
  quality_label?: string;
  transaction_count?: number;
  balance_check?: BalanceCheckData | null;
  transactions?: Array<{
    date?: string;
    description?: string;
    amount?: number;
    direction?: string;
    is_income?: boolean;
    flags?: string[];
  }>;
  created_at?: number;
  view_count?: number;
  download_csv_url?: string;
  download_xlsx_url?: string;
  error?: string;
};

const card: React.CSSProperties = {
  background: "#fff",
  border: "1px solid #e6ebf2",
  borderRadius: 20,
  boxShadow: "0 20px 60px -30px rgba(15,23,42,.25)",
  padding: "24px",
};

const btnPrimary: React.CSSProperties = {
  background: "#0f172a",
  color: "#fff",
  border: 0,
  borderRadius: 12,
  padding: "12px 22px",
  fontWeight: 800,
  fontSize: 15,
  cursor: "pointer",
  marginRight: 10,
};

const btnSecondary: React.CSSProperties = {
  background: "#f1f5f9",
  color: "#0f172a",
  border: "1px solid #e2e8f0",
  borderRadius: 12,
  padding: "12px 18px",
  fontWeight: 700,
  fontSize: 14,
  cursor: "pointer",
};

export default function ResultsPage() {
  const params = useParams();
  const result_id = params.result_id as string;

  const [result, setResult] = useState<ResultData | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!result_id) return;

    fetch(`${API}/api/results/${result_id}`)
      .then((r) => r.json())
      .then((d) => {
        setResult(d);
        setLoading(false);
      })
      .catch((e) => {
        console.error(e);
        setResult({ error: "Failed to load result" });
        setLoading(false);
      });
  }, [result_id]);

  const getQualityColor = (score: number) => {
    if (score >= 85) return "#10b981"; // green
    if (score >= 70) return "#f59e0b"; // amber
    if (score >= 50) return "#ef4444"; // red
    return "#6b7280"; // gray
  };

  const copyToClipboard = () => {
    const url = `${typeof window !== "undefined" ? window.location.origin : ""}${
      typeof window !== "undefined" ? window.location.pathname : ""
    }`;
    navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px", textAlign: "center" }}>
        <div style={{ fontSize: 48, marginBottom: 20 }}>⏳</div>
        <p style={{ color: "#64748b" }}>Loading result...</p>
      </div>
    );
  }

  if (result?.error || !result?.ok) {
    return (
      <div style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px", textAlign: "center" }}>
        <div style={{ fontSize: 48, marginBottom: 20 }}>❌</div>
        <p style={{ color: "#ef4444", fontSize: 18 }}>{result?.error || "Result not found"}</p>
        <p style={{ color: "#64748b", marginTop: 8 }}>This result may have expired (7 day TTL) or the link is invalid.</p>
        <a href="/" style={{ color: "#0f172a", textDecoration: "underline", marginTop: 20, display: "inline-block" }}>
          ← Back to converter
        </a>
      </div>
    );
  }

  const createdDate = result.created_at
    ? new Date(result.created_at * 1000).toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "";

  return (
    <div style={{ background: "#f6f8fb", minHeight: "100vh" }}>
      {/* Header */}
      <header style={{ position: "sticky", top: 0, zIndex: 50, backdropFilter: "blur(12px)", background: "rgba(255,255,255,.86)", borderBottom: "1px solid #e6ebf2" }}>
        <div style={{ maxWidth: 1120, margin: "0 auto", padding: "12px 20px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <a href="/" style={{ fontWeight: 900, fontSize: 19, letterSpacing: "-0.5px", textDecoration: "none", color: "#0f172a" }}>
            <span style={{ display: "inline-flex", width: 28, height: 28, borderRadius: 8, background: "#0f172a", color: "#fff", alignItems: "center", justifyContent: "center", marginRight: 8, fontSize: 15 }}>
              ▦
            </span>
            SheetHub
          </a>
          <a href="/" style={{ color: "#475569", textDecoration: "none", fontWeight: 600, fontSize: 14 }}>
            ← Back
          </a>
        </div>
      </header>

      {/* Main Content */}
      <main style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px" }}>
        {/* Title */}
        <div style={{ marginBottom: 32 }}>
          <h1 style={{ fontSize: 42, lineHeight: 1.1, letterSpacing: "-1px", margin: "0 0 12px", fontWeight: 900 }}>
            ✅ Conversion Complete
          </h1>
          <p style={{ color: "#64748b", fontSize: 16, margin: 0 }}>
            {result.file_name} · {result.transaction_count} transactions · {createdDate}
          </p>
        </div>

        {/* Balance Check Card */}
        {result.balance_check && (
          <div
            style={{
              ...card,
              marginBottom: 24,
              border: result.balance_check.verified
                ? "1px solid #86efac"
                : result.balance_check.status === "mismatch"
                ? "1px solid #fecaca"
                : "1px solid #e6ebf2",
              background: result.balance_check.verified
                ? "#f0fdf4"
                : result.balance_check.status === "mismatch"
                ? "#fef2f2"
                : "#fff",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <span style={{ fontSize: 22 }}>
                {result.balance_check.verified ? "✅" : result.balance_check.status === "mismatch" ? "⚠️" : "ℹ️"}
              </span>
              <h2 style={{ fontSize: 19, margin: 0, fontWeight: 900, color: result.balance_check.verified ? "#166534" : result.balance_check.status === "mismatch" ? "#b91c1c" : "#334155" }}>
                {result.balance_check.verified
                  ? "Balance Verified"
                  : result.balance_check.status === "mismatch"
                  ? "Balance Mismatch"
                  : "Balance Check Unavailable"}
              </h2>
            </div>
            <p style={{ fontSize: 14, color: "#475569", margin: "0 0 16px", lineHeight: 1.6 }}>
              {result.balance_check.message}
            </p>
            {result.balance_check.opening_balance != null && (
              <div className="sh-auto-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: 10 }}>
                {[
                  ["Opening balance", result.balance_check.opening_balance],
                  ["Total credits", result.balance_check.total_credits],
                  ["Total debits", result.balance_check.total_debits],
                  ["Expected closing", result.balance_check.expected_closing],
                  ["Statement closing", result.balance_check.closing_balance],
                  ["Difference", result.balance_check.difference],
                ].map(([label, val]) => (
                  <div key={String(label)} style={{ background: "#fff", border: "1px solid #e6ebf2", borderRadius: 10, padding: "10px 12px" }}>
                    <div style={{ color: "#64748b", fontSize: 11, marginBottom: 4 }}>{label}</div>
                    <div
                      style={{
                        fontWeight: 800,
                        fontSize: 15,
                        color:
                          label === "Difference"
                            ? val != null && Math.abs(Number(val)) > 0.02
                              ? "#b91c1c"
                              : "#166534"
                            : "#0f172a",
                      }}
                    >
                      {val == null
                        ? "—"
                        : `$${Number(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Quality Score Card */}
        <div className="sh-grid-2col" style={{ ...card, marginBottom: 32, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, alignItems: "center" }}>
          <div>
            <p style={{ fontSize: 14, color: "#64748b", margin: "0 0 12px" }}>Data Quality Score</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
              <div style={{ fontSize: 48, fontWeight: 900, color: getQualityColor(result.quality_score || 0) }}>
                {Math.round(result.quality_score || 0)}
              </div>
              <div style={{ fontSize: 16, fontWeight: 600, color: "#334155" }}>/ 100</div>
            </div>
            <p style={{ fontSize: 13, color: "#64748b", margin: "8px 0 0" }}>
              <strong>{result.quality_label}</strong>
              <br />
              All validation checks passed
            </p>
          </div>

          {/* Share Button */}
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div>
              <button
                onClick={copyToClipboard}
                style={{
                  ...btnPrimary,
                  width: "100%",
                  marginRight: 0,
                  background: copied ? "#10b981" : "#0f172a",
                }}
              >
                {copied ? "✓ Copied!" : "📋 Copy Link"}
              </button>
            </div>
            <div style={{ display: "flex", gap: 10 }}>
              <a
                href={result.download_xlsx_url}
                style={{
                  ...btnSecondary,
                  flex: 1,
                  textAlign: "center",
                  textDecoration: "none",
                  display: "block",
                }}
              >
                📊 Excel
              </a>
              <a
                href={result.download_csv_url}
                style={{
                  ...btnSecondary,
                  flex: 1,
                  textAlign: "center",
                  textDecoration: "none",
                  display: "block",
                }}
              >
                📄 CSV
              </a>
            </div>
          </div>
        </div>

        {/* Transactions Table */}
        <div style={card}>
          <h2 style={{ fontSize: 20, margin: "0 0 20px", fontWeight: 900 }}>Extracted Transactions</h2>

          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
              <thead>
                <tr style={{ borderBottom: "2px solid #e6ebf2" }}>
                  <th style={{ padding: "12px 8px", textAlign: "left", fontWeight: 600, color: "#334155" }}>Date</th>
                  <th style={{ padding: "12px 8px", textAlign: "left", fontWeight: 600, color: "#334155" }}>Description</th>
                  <th style={{ padding: "12px 8px", textAlign: "right", fontWeight: 600, color: "#334155" }}>Amount</th>
                  <th style={{ padding: "12px 8px", textAlign: "left", fontWeight: 600, color: "#334155" }}>Direction</th>
                  <th style={{ padding: "12px 8px", textAlign: "left", fontWeight: 600, color: "#334155" }}>Flags</th>
                </tr>
              </thead>
              <tbody>
                {result.transactions && result.transactions.length > 0 ? (
                  result.transactions.map((t, i) => {
                    const dir = t.direction || (t.is_income ? "income" : "expense");
                    return (
                    <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                      <td style={{ padding: "12px 8px", color: "#0f172a" }}>{t.date || "—"}</td>
                      <td style={{ padding: "12px 8px", color: "#0f172a", maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {t.description || "—"}
                      </td>
                      <td
                        style={{
                          padding: "12px 8px",
                          textAlign: "right",
                          color: t.amount && t.amount > 0 ? "#10b981" : "#ef4444",
                          fontWeight: 600,
                        }}
                      >
                        {t.amount ? `${t.amount > 0 ? "+" : "−"}$${Math.abs(t.amount).toFixed(2)}` : "—"}
                      </td>
                      <td style={{ padding: "12px 8px" }}>
                        <span
                          style={{
                            background: dir === "income" ? "#dcfce7" : "#fee2e2",
                            color: dir === "income" ? "#166534" : "#991b1b",
                            padding: "4px 8px",
                            borderRadius: 6,
                            fontSize: 12,
                            fontWeight: 600,
                          }}
                        >
                          {dir}
                        </span>
                      </td>
                      <td style={{ padding: "12px 8px", color: "#64748b", fontSize: 12 }}>
                        {t.flags && t.flags.length > 0 ? (
                          <span style={{ background: "#fef3c7", color: "#92400e", padding: "4px 8px", borderRadius: 4 }}>
                            {t.flags.join(", ")}
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={5} style={{ padding: "24px", textAlign: "center", color: "#64748b" }}>
                      No transactions found
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {result.transaction_count && result.transaction_count > (result.transactions?.length || 0) && (
            <p style={{ fontSize: 13, color: "#94a3b8", marginTop: 12 }}>
              Showing {result.transactions?.length || 0} of {result.transaction_count} transactions. Download file for complete data.
            </p>
          )}
        </div>

        {/* CTA */}
        <div style={{ marginTop: 40, textAlign: "center" }}>
          <a href="/" style={btnPrimary}>
            ← Convert More PDFs
          </a>
        </div>
      </main>

      {/* Footer */}
      <footer style={{ borderTop: "1px solid #e6ebf2", marginTop: 64, background: "#fff" }}>
        <div style={{ maxWidth: 1120, margin: "0 auto", padding: "28px 20px", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12, fontSize: 13, color: "#64748b" }}>
          <span>© 2026 SheetHub · Convert PDFs you own. Files used only for conversion, never stored.</span>
          <span style={{ display: "flex", gap: 16 }}>
            <a href="/privacy" style={{ color: "#64748b", textDecoration: "none" }}>
              Privacy
            </a>
            <a href="/terms" style={{ color: "#64748b", textDecoration: "none" }}>
              Terms
            </a>
          </span>
        </div>
      </footer>
    </div>
  );
}
