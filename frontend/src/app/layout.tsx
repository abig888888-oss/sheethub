import type { Metadata } from "next";
import Script from "next/script";

export const metadata: Metadata = {
  title: "SheetHub — Bank Statement to Excel in Seconds",
  description:
    "Upload a bank statement PDF you own, preview the table, download XLSX/CSV. Every file is balance-verified against your statement totals. Free trial: 5 pages total, pay only for more pages.",
  keywords: "bank statement to excel, pdf to excel, convert pdf, table extraction, balance verified bank statement",
  
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "https://pdfsheetly.vip",
    siteName: "SheetHub",
    title: "Bank Statement to Excel in Seconds | SheetHub",
    description: "Convert bank statements and PDFs to Excel — with an automatic balance check against your statement totals. Batch process up to 30 files. Free trial, no card required.",
    images: [
      {
        url: "https://pdfsheetly.vip/og-image.png",
        width: 1200,
        height: 630,
        alt: "SheetHub - Convert Bank Statements and PDFs to Excel",
        type: "image/png",
      },
    ],
  },
  
  twitter: {
    card: "summary_large_image",
    title: "Bank Statement to Excel | SheetHub",
    description: "Convert PDFs to Excel in seconds — balance-verified against your statement totals",
    images: ["https://pdfsheetly.vip/og-image.png"],
    creator: "@sheetHub",
  },
  
  alternates: {
    canonical: "https://pdfsheetly.vip",
  },
  
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-snippet": -1,
      "max-image-preview": "large",
      "max-video-preview": -1,
    },
  },
};

const NAV: React.CSSProperties = {
  position: "sticky",
  top: 0,
  zIndex: 50,
  backdropFilter: "blur(12px)",
  background: "rgba(255,255,255,.86)",
  borderBottom: "1px solid #e6ebf2",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const GA_ID = "G-NXL4XYQX96";
  
  return (
    <html lang="en">
      <head>
        <link rel="sitemap" href="https://pdfsheetly.vip/sitemap.xml" />
        <link rel="canonical" href="https://pdfsheetly.vip" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta charSet="utf-8" />
        
        {/* Google Analytics 4 */}
        <Script
          src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`}
          strategy="afterInteractive"
        />
        <Script
          id="google-analytics"
          strategy="afterInteractive"
          dangerouslySetInnerHTML={{
            __html: `
              window.dataLayer = window.dataLayer || [];
              function gtag(){dataLayer.push(arguments);}
              gtag('js', new Date());
              gtag('config', '${GA_ID}', {
                page_path: window.location.pathname,
              });
            `,
          }}
        />
      </head>
      <style dangerouslySetInnerHTML={{ __html: `
        /*
          Site-wide responsive rules.

          These pages are built with inline styles only (no CSS framework),
          so anything that needs to change at a breakpoint has to be done
          here.  The old rule lived at the bottom of page.tsx and matched
          ` + "`div[style*=\"gridTemplateColumns\"]`" + ` — but React serialises
          the inline style as ` + "`grid-template-columns`" + `, so it matched nothing
          and the mobile layout was broken everywhere.
        */
        @media (max-width: 900px) {
          .sh-grid-hero { grid-template-columns: 1fr !important; }
          .sh-grid-2col { grid-template-columns: 1fr !important; }
          .sh-plans-grid { grid-template-columns: 1fr !important; }
          h1 { font-size: 36px !important; }
        }
        @media (max-width: 560px) {
          .sh-grid-hero { padding: 32px 16px 20px !important; gap: 20px !important; }
          .sh-grid-2col { padding-left: 16px !important; padding-right: 16px !important; }
          .sh-nav { gap: 12px !important; font-size: 13px !important; }
          h1 { font-size: 30px !important; letter-spacing: -0.8px !important; }
        }
        /* Grid children must be allowed to shrink, otherwise wide content
           (long URLs, tables, the Google sign-in iframe) forces the whole
           page to scroll sideways. */
        .sh-grid-hero > *, .sh-grid-2col > *, .sh-plans-grid > * { min-width: 0; }
        .sh-grid-hero img, .sh-grid-2col img, .sh-plans-grid img { max-width: 100%; height: auto; }
        /* Long unbroken strings (share links, file names) */
        .sh-grid-hero *, .sh-grid-2col * { overflow-wrap: anywhere; }
        /*
          Safety net: nothing should ever make the page wider than the
          screen.  overflow-x: hidden on the body prevents a single
          mis-sized third-party widget (the Google button, an embedded
          table) from creating a horizontal scroll for the whole page.
        */
        html, body {
          max-width: 100%;
          overflow-x: hidden;
        }
        /*
          repeat(auto-fit, minmax(280px, 1fr)) does not collapse on a
          phone: when the minimum track width exceeds the space available
          inside the padded card, the grid keeps one wide column and the
          page scrolls sideways.  Letting the track shrink to the content
          width fixes it without changing the desktop layout.
        */
        @media (max-width: 560px) {
          .sh-social-grid,
          .sh-auto-grid {
            grid-template-columns: minmax(0, 1fr) !important;
          }
        }
        /*
          Google renders its sign-in button inside an iframe with a fixed
          pixel width, which ignores the width we passed to renderButton()
          once the viewport shrinks further.  Clamp the iframe with CSS so
          it can never push the page wider than the screen.
        */
        #sheethub-google-btn,
        #sheethub-google-btn iframe,
        #sheethub-google-btn div {
          max-width: 100% !important;
        }
        #sheethub-google-btn iframe {
          width: 100% !important;
        }
      ` }} />
      <body
        suppressHydrationWarning
        style={{ fontFamily: "Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif", margin: 0, background: "#f6f8fb", color: "#0f172a" }}
      >
        <header style={NAV}>
          <div style={{ maxWidth: 1120, margin: "0 auto", padding: "12px 20px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <a href="/" style={{ fontWeight: 900, fontSize: 19, letterSpacing: -0.5, textDecoration: "none", color: "#0f172a" }}>
              <span style={{ display: "inline-flex", width: 28, height: 28, borderRadius: 8, background: "#0f172a", color: "#fff", alignItems: "center", justifyContent: "center", marginRight: 8, fontSize: 15 }}>▦</span>
              SheetHub
            </a>
            <nav className="sh-nav" style={{ display: "flex", gap: 18, fontSize: 14, alignItems: "center", flexWrap: "wrap" }}>
              <a href="/" style={{ color: "#475569", textDecoration: "none" }}>Home</a>
              <a href="/#banks" style={{ color: "#475569", textDecoration: "none" }}>Banks</a>
              <a href="/pricing" style={{ color: "#475569", textDecoration: "none" }}>Pricing</a>
              <a href="/privacy" style={{ color: "#475569", textDecoration: "none" }}>Privacy</a>
              <a
                href="/pricing"
                style={{ background: "#0f172a", color: "#fff", borderRadius: 999, padding: "9px 18px", textDecoration: "none", fontWeight: 700 }}
              >
                Get pages
              </a>
            </nav>
          </div>
        </header>
        {children}
        <footer style={{ borderTop: "1px solid #e6ebf2", marginTop: 64, background: "#fff" }}>
          <div style={{ maxWidth: 1120, margin: "0 auto", padding: "28px 20px", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12, fontSize: 13, color: "#64748b" }}>
            <span>© {new Date().getFullYear()} SheetHub · Convert PDFs you own. Files used only for conversion, never stored.</span>
            <span style={{ display: "flex", gap: 16 }}>
              <a href="/pricing" style={{ color: "#64748b" }}>Pricing</a>
              <a href="/privacy" style={{ color: "#64748b" }}>Privacy</a>
              <a href="/terms" style={{ color: "#64748b" }}>Terms</a>
            </span>
          </div>
        </footer>
      </body>
    </html>
  );
}
