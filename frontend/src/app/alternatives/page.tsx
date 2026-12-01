"use client";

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
};

export default function AlternativesPage() {
  const competitors = [
    { name: "SheetHub", feature1: "✓", feature2: "✓", feature3: "✓", feature4: "✓", price: "$12/mo" },
    { name: "Tabula", feature1: "✓", feature2: "—", feature3: "—", feature4: "✓", price: "Free" },
    { name: "Parsio", feature1: "✓", feature2: "✓", feature3: "✓", feature4: "✗", price: "$399+/mo" },
    { name: "Google Drive", feature1: "✓", feature2: "—", feature3: "✗", feature4: "✓", price: "Free" },
  ];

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

      <main style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px" }}>
        {/* Title */}
        <div style={{ marginBottom: 56, textAlign: "center" }}>
          <h1 style={{ fontSize: 42, lineHeight: 1.1, letterSpacing: "-1px", margin: "0 0 12px", fontWeight: 900 }}>
            SheetHub vs Other PDF Converters
          </h1>
          <p style={{ color: "#64748b", fontSize: 16, margin: 0, maxWidth: 600, marginLeft: "auto", marginRight: "auto" }}>
            See how SheetHub compares to popular alternatives for converting bank statements to Excel.
          </p>
        </div>

        {/* Comparison Table */}
        <div style={card}>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ borderBottom: "2px solid #e6ebf2" }}>
                  <th style={{ padding: "12px 16px", textAlign: "left", fontWeight: 700, color: "#334155" }}>Feature</th>
                  <th style={{ padding: "12px 16px", textAlign: "center", fontWeight: 700, color: "#0f172a", background: "#eff6ff" }}>
                    SheetHub
                  </th>
                  <th style={{ padding: "12px 16px", textAlign: "center", fontWeight: 700, color: "#334155" }}>Tabula</th>
                  <th style={{ padding: "12px 16px", textAlign: "center", fontWeight: 700, color: "#334155" }}>Parsio</th>
                  <th style={{ padding: "12px 16px", textAlign: "center", fontWeight: 700, color: "#334155" }}>Google Drive</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { feature: "Auto Table Detection", sh: "✓", tab: "✓", par: "✓", gd: "✓" },
                  { feature: "Transaction Categorization", sh: "✓", tab: "—", par: "✓", gd: "—" },
                  { feature: "Quality Scoring", sh: "✓", tab: "—", par: "—", gd: "—" },
                  { feature: "Batch Processing", sh: "✓", tab: "✓", par: "✓", gd: "✓" },
                  { feature: "50+ Bank Support", sh: "✓", tab: "✓", par: "✓", gd: "—" },
                  { feature: "No File Storage", sh: "✓", tab: "✓", par: "—", gd: "—" },
                  { feature: "Free Trial", sh: "✓ 5 pages", tab: "✓ Unlimited", par: "✗", gd: "✓ Unlimited" },
                  { feature: "Pricing", sh: "$12-99", tab: "Free", par: "$399+/mo", gd: "Free" },
                ].map((row, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                    <td style={{ padding: "12px 16px", fontWeight: 600, color: "#0f172a" }}>{row.feature}</td>
                    <td style={{ padding: "12px 16px", textAlign: "center", color: "#10b981", background: "rgba(16,185,129,.05)" }}>
                      {row.sh}
                    </td>
                    <td style={{ padding: "12px 16px", textAlign: "center", color: row.tab === "✓" ? "#0f172a" : "#94a3b8" }}>
                      {row.tab}
                    </td>
                    <td style={{ padding: "12px 16px", textAlign: "center", color: row.par === "✓" ? "#0f172a" : "#94a3b8" }}>
                      {row.par}
                    </td>
                    <td style={{ padding: "12px 16px", textAlign: "center", color: row.gd === "✓" ? "#0f172a" : "#94a3b8" }}>
                      {row.gd}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Details */}
        <div className="sh-grid-2col" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, marginTop: 40 }}>
          {[
            {
              title: "Why SheetHub?",
              items: [
                "✓ Automatic transaction categorization saves time",
                "✓ Quality scoring ensures data accuracy",
                "✓ Affordable pricing ($12-99 lifetime plans)",
                "✓ No subscription trap — pay once, use forever",
                "✓ Fast processing — results in seconds",
                "✓ Works with 50+ banks worldwide",
              ],
            },
            {
              title: "Better Than Tabula",
              items: [
                "✓ Tabula is desktop software (manual work)",
                "✓ No transaction categorization",
                "✓ Less intuitive UI",
                "✗ SheetHub is 100% online, zero install",
                "✗ Tabula has limited bank support",
                "✓ SheetHub provides email support",
              ],
            },
          ].map((section, i) => (
            <div key={i} style={card}>
              <h2 style={{ fontSize: 18, fontWeight: 900, marginBottom: 16, color: "#0f172a" }}>
                {section.title}
              </h2>
              <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 12 }}>
                {section.items.map((item, j) => (
                  <li key={j} style={{ color: "#334155", fontSize: 14, lineHeight: 1.5 }}>
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* CTA */}
        <div style={{ marginTop: 40, textAlign: "center" }}>
          <div style={{ marginBottom: 20 }}>
            <h3 style={{ fontSize: 20, fontWeight: 900, margin: "0 0 8px", color: "#0f172a" }}>
              Try SheetHub Free
            </h3>
            <p style={{ color: "#64748b", margin: 0 }}>5 pages total. No card required.</p>
          </div>
          <a href="/" style={{ display: "inline-block" }}>
            <button style={btnPrimary}>Start Converting →</button>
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
