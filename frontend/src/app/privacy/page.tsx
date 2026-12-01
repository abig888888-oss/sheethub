export const metadata = {
  title: "Privacy — SheetHub",
  description:
    "SheetHub privacy: what we collect, why, and for how long. Covers the web app and the Chrome extension.",
};

const SECTIONS = [
  {
    h: "What we collect",
    p: [
      "Your account: your email address, and a salted hash of your password (never the password itself). If you sign in with Google we receive only your email address and a verified identity token — we never see your Google password.",
      "Files you convert: the PDF you upload, plus the transaction rows we extract from it.",
      "Usage counts: how many pages you have converted, so we can apply your plan's limit.",
    ],
  },
  {
    h: "How your files are handled",
    p: [
      "Your PDF is uploaded over HTTPS to our servers and processed in memory for table extraction.",
      "The original PDF is deleted from our disk immediately after the tables are detected — it does not sit around waiting for you to finish.",
      "The extracted transaction rows are kept so you can open the result again or download it later. These expire automatically and are removed when you delete your account.",
      "We do not use the contents of your bank statements for advertising, model training, or analytics.",
    ],
  },
  {
    h: "The Chrome extension",
    p: [
      "The extension is a client for the same service as this website. It does not have its own separate data collection.",
      "Your login token and preferences (export mode, API server address) are stored in your browser's local extension storage. We cannot read them without your action.",
      "The extension requests four permissions: storage (your token and preferences), activeTab (so \"open in web app\" knows where to send you), downloads (to save the Excel file), and alarms (a periodic check that your session is still valid). It asks for access to pdfsheetly.vip only, and cannot read any other site.",
      "Because the extension uses the same backend as the website, an uploaded PDF is transmitted to and processed on our servers exactly as described above. If you need a tool that never touches a server, this is not it — we would rather tell you plainly than imply otherwise.",
    ],
  },
  {
    h: "Who we share it with",
    p: [
      "Nobody. We do not sell, rent, or trade your data. We do not share your statement contents with advertisers, data brokers, or analytics vendors.",
      "Two processors handle data on our behalf: our hosting provider (server storage and network delivery) and Dodo Payments (payments only — they handle your card number, we never see or store it).",
      "We will disclose information only if legally compelled by valid legal process.",
    ],
  },
  {
    h: "Your rights",
    p: [
      "You can download your converted results at any time.",
      "You can request a copy of your data, or deletion of your account and everything associated with it, by emailing us. We action deletion requests within 30 days.",
      "You can stop using the service at any time without penalty.",
    ],
  },
];

export default function Privacy() {
  return (
    <main style={{ maxWidth: 820, margin: "0 auto", padding: "48px 20px" }}>
      <h1 style={{ fontSize: 34, letterSpacing: -0.5, margin: "0 0 8px" }}>Privacy Policy</h1>
      <p style={{ color: "#64748b", margin: "0 0 36px", fontSize: 15 }}>
        Last updated: 30 November 2026. Covers the SheetHub web app and the Chrome
        extension.
      </p>

      {SECTIONS.map((s) => (
        <section key={s.h} style={{ marginBottom: 30 }}>
          <h2 style={{ fontSize: 19, letterSpacing: -0.3, margin: "0 0 10px" }}>{s.h}</h2>
          {s.p.map((para, i) => (
            <p key={i} style={{ color: "#475569", lineHeight: 1.8, margin: "0 0 12px" }}>
              {para}
            </p>
          ))}
        </section>
      ))}

      <section style={{ marginBottom: 30 }}>
        <h2 style={{ fontSize: 19, letterSpacing: -0.3, margin: "0 0 10px" }}>Contact</h2>
        <p style={{ color: "#475569", lineHeight: 1.8, margin: 0 }}>
          Questions, access requests, or deletion requests:{" "}
          <b>abig888888@gmail.com</b>
        </p>
      </section>

      <p style={{ marginTop: 24 }}>
        <a href="/" style={{ color: "#2563eb" }}>
          ← Back home
        </a>
      </p>
    </main>
  );
}
