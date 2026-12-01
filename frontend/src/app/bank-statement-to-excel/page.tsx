'use client';

import { useState } from 'react';

const card: React.CSSProperties = {
  background: '#fff',
  border: '1px solid #e6ebf2',
  borderRadius: 20,
  boxShadow: '0 20px 60px -30px rgba(15,23,42,.25)',
};

const btnPrimary: React.CSSProperties = {
  background: '#0f172a',
  color: '#fff',
  border: 0,
  borderRadius: 12,
  padding: '12px 22px',
  fontWeight: 800,
  fontSize: 15,
  cursor: 'pointer',
};

const btnGhost: React.CSSProperties = {
  background: '#f1f5f9',
  color: '#0f172a',
  border: '1px solid #e2e8f0',
  borderRadius: 12,
  padding: '12px 18px',
  fontWeight: 700,
  fontSize: 14,
  cursor: 'pointer',
};

export default function BankStatementToExcel() {
  const [copied, setCopied] = useState(false);

  const copyCode = () => {
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <main style={{ background: '#f6f8fb', color: '#0f172a' }}>
      {/* NAV */}
      <header
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 50,
          backdropFilter: 'blur(12px)',
          background: 'rgba(255,255,255,.86)',
          borderBottom: '1px solid #e6ebf2',
        }}
      >
        <div
          style={{
            maxWidth: 1120,
            margin: '0 auto',
            padding: '12px 20px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <a href="/" style={{ fontWeight: 900, fontSize: 19, letterSpacing: -0.5, textDecoration: 'none', color: '#0f172a' }}>
            <span
              style={{
                display: 'inline-flex',
                width: 28,
                height: 28,
                borderRadius: 8,
                background: '#0f172a',
                color: '#fff',
                alignItems: 'center',
                justifyContent: 'center',
                marginRight: 8,
                fontSize: 15,
              }}
            >
              ▦
            </span>
            SheetHub
          </a>
          <nav style={{ display: 'flex', gap: 18, fontSize: 14, alignItems: 'center' }}>
            <a href="/" style={{ color: '#475569', textDecoration: 'none' }}>
              Home
            </a>
            <a href="/#banks" style={{ color: '#475569', textDecoration: 'none' }}>
              Banks
            </a>
            <a href="/pricing" style={{ color: '#475569', textDecoration: 'none' }}>
              Pricing
            </a>
            <a
              href="/pricing"
              style={{
                background: '#0f172a',
                color: '#fff',
                borderRadius: 999,
                padding: '9px 18px',
                textDecoration: 'none',
                fontWeight: 700,
              }}
            >
              Get pages
            </a>
          </nav>
        </div>
      </header>

      {/* HERO */}
      <section style={{ background: 'radial-gradient(1000px 420px at 20% -40px,#dbeafe 0%,transparent 60%),#f6f8fb', padding: '56px 20px 28px' }}>
        <div style={{ maxWidth: 920, margin: '0 auto' }}>
          <h1 style={{ fontSize: 48, lineHeight: 1.1, letterSpacing: -1, margin: '0 0 16px', fontWeight: 900 }}>
            Convert Bank Statements to <span style={{ background: 'linear-gradient(90deg,#2563eb,#06b6d4)', WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent' }}>Excel Online</span>
          </h1>
          <p style={{ fontSize: 18, color: '#475569', lineHeight: 1.6, margin: '0 0 20px', maxWidth: 700 }}>
            Stop copying transaction data manually. Upload your bank statement PDF and get an Excel file with perfectly extracted tables in seconds. Works with Chase, Bank of America, Wells Fargo, Citibank, and 50+ more banks.
          </p>
          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            <a href="/">
              <button style={btnPrimary}>Try Free Now →</button>
            </a>
            <a href="/#faq">
              <button style={btnGhost}>Learn More</button>
            </a>
          </div>
        </div>
      </section>

      {/* WHY THIS IS NEEDED */}
      <section style={{ maxWidth: 920, margin: '0 auto', padding: '56px 20px' }}>
        <h2 style={{ fontSize: 32, margin: '0 0 20px', fontWeight: 900 }}>Why Convert Bank Statements to Excel?</h2>
        <p style={{ fontSize: 16, color: '#475569', lineHeight: 1.8, margin: '0 0 28px', maxWidth: 700 }}>
          Bank statements are essential for accounting, tax prep, loan applications, and business reconciliation. But manual data entry is slow, error-prone, and wastes hours every month.
        </p>

        <div className="sh-auto-grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 20 }}>
          {[
            { title: 'Accountants & Bookkeepers', desc: 'Process 50+ statements monthly in minutes, not days. Auto-verify balances.' },
            { title: 'Finance Teams', desc: 'Automate bank reconciliation for QuickBooks, Xero, and Excel workflows.' },
            { title: 'Tax Preparation', desc: 'Extract income and expense data for W2, 1099, and business tax forms.' },
            { title: 'Loan Applications', desc: 'Prepare business bank statements quickly for SBA loans and credit lines.' },
            { title: 'Business Owners', desc: 'Track cash flow and spending patterns without manual spreadsheet updates.' },
            { title: 'Remote Workers', desc: 'Expense tracking and reimbursement requests made simple.' },
          ].map((item) => (
            <div key={item.title} style={{ ...card, padding: 20 }}>
              <div style={{ fontSize: 15, fontWeight: 900, marginBottom: 8 }}>{item.title}</div>
              <div style={{ fontSize: 14, color: '#64748b' }}>{item.desc}</div>
            </div>
          ))}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section style={{ background: '#fff', borderTop: '1px solid #e6ebf2', borderBottom: '1px solid #e6ebf2', padding: '56px 20px' }}>
        <div style={{ maxWidth: 920, margin: '0 auto' }}>
          <h2 style={{ fontSize: 32, margin: '0 0 40px', fontWeight: 900, textAlign: 'center' }}>How to Convert Bank Statements to Excel</h2>

          {[
            {
              step: 1,
              title: 'Upload Your PDF',
              desc: 'Drag and drop your bank statement PDF (or any invoice). We support PDF files up to 50MB. You can upload up to 30 files at once.',
            },
            {
              step: 2,
              title: 'We Extract and Verify the Table',
              desc: 'Our engine finds the transaction table, reads Debit and Credit columns separately so every row keeps its true direction, then reconciles the totals against your statement\'s own opening and closing balances.',
            },
            {
              step: 3,
              title: 'Download as Excel or CSV',
              desc: 'Preview the data instantly. Download as XLSX (Excel) or CSV (spreadsheet software). Import directly into QuickBooks, Xero, or Google Sheets.',
            },
            {
              step: 4,
              title: 'Use in Your Workflow',
              desc: 'Paste into your accounting software, build reports, or automate with Zapier. Use for reconciliation, expense tracking, or tax prep.',
            },
          ].map((item) => (
            <div key={item.step} style={{ display: 'flex', gap: 20, margin: '0 0 32px', alignItems: 'flex-start' }}>
              <div
                style={{
                  width: 50,
                  height: 50,
                  borderRadius: 50,
                  background: '#0f172a',
                  color: '#fff',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontWeight: 900,
                  fontSize: 18,
                  flexShrink: 0,
                }}
              >
                {item.step}
              </div>
              <div>
                <h3 style={{ fontSize: 18, fontWeight: 900, margin: '0 0 8px' }}>{item.title}</h3>
                <p style={{ fontSize: 15, color: '#64748b', margin: 0, lineHeight: 1.6 }}>{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* SUPPORTED BANKS */}
      <section style={{ maxWidth: 920, margin: '0 auto', padding: '56px 20px' }}>
        <h2 style={{ fontSize: 32, margin: '0 0 20px', fontWeight: 900 }}>50+ Banks Supported</h2>
        <p style={{ fontSize: 16, color: '#475569', lineHeight: 1.8, margin: '0 0 24px' }}>
          Our converter works with any text-based bank statement PDF. Here are the most common banks:
        </p>
        <div
          className="sh-auto-grid"
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
            gap: 12,
          }}
        >
          {[
            'Chase',
            'Bank of America',
            'Wells Fargo',
            'Citibank',
            'Capital One',
            'HSBC',
            'Revolut',
            'Wise',
            'TD Bank',
            'US Bank',
            'PNC Bank',
            'Ally Bank',
            'Charles Schwab',
            'Fidelity',
            'Crypto.com',
            'Kraken',
          ].map((bank) => (
            <div
              key={bank}
              style={{
                background: '#fff',
                border: '1px solid #e2e8f0',
                borderRadius: 10,
                padding: '12px 16px',
                fontSize: 14,
                fontWeight: 600,
                textAlign: 'center',
              }}
            >
              {bank}
            </div>
          ))}
        </div>
        <p style={{ fontSize: 13, color: '#94a3b8', marginTop: 20 }}>
          + 30+ more banks. Any PDF statement works, including credit cards, investment accounts, and business accounts.
        </p>
      </section>

      {/* COMPARISON */}
      <section style={{ background: '#f8fafc', borderTop: '1px solid #e6ebf2', borderBottom: '1px solid #e6ebf2', padding: '56px 20px' }}>
        <div style={{ maxWidth: 920, margin: '0 auto' }}>
          <h2 style={{ fontSize: 32, margin: '0 0 40px', fontWeight: 900, textAlign: 'center' }}>Why Not Copy-Paste or Use Other Tools?</h2>

          <div style={{ overflowX: 'auto', marginBottom: 20 }}>
            <table
              style={{
                width: '100%',
                borderCollapse: 'collapse',
                fontSize: 14,
              }}
            >
              <thead>
                <tr style={{ background: '#0f172a', color: '#fff' }}>
                  <th style={{ padding: '12px 16px', textAlign: 'left', fontWeight: 900 }}>Feature</th>
                  <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: 700 }}>Manual Copy-Paste</th>
                  <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: 700 }}>Excel Macros</th>
                  <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: 700 }}>Smallpdf</th>
                  <th style={{ padding: '12px 16px', textAlign: 'center', fontWeight: 700, color: '#fff' }}>SheetHub</th>
                </tr>
              </thead>
              <tbody>
                {[
                  {
                    feature: 'Batch Processing (30 at once)',
                    manual: '❌',
                    macro: '⚠️',
                    smallpdf: '❌',
                    sheethub: '✅',
                  },
                  {
                    feature: 'Bank Statement Optimization',
                    manual: '❌',
                    macro: '⚠️',
                    smallpdf: '❌',
                    sheethub: '✅',
                  },
                  {
                    feature: 'Free Plan (No Card)',
                    manual: '✅',
                    macro: '✅',
                    smallpdf: '⚠️',
                    sheethub: '✅',
                  },
                  {
                    feature: 'No Watermarks',
                    manual: '✅',
                    macro: '✅',
                    smallpdf: '❌',
                    sheethub: '✅',
                  },
                  {
                    feature: 'Failed Conversions Free',
                    manual: 'N/A',
                    macro: 'N/A',
                    smallpdf: '❌',
                    sheethub: '✅',
                  },
                  {
                    feature: 'Time per Statement',
                    manual: '15-30 min',
                    macro: '5-10 min',
                    smallpdf: '2-3 min',
                    sheethub: '2 sec',
                  },
                ].map((row, i) => (
                  <tr key={i} style={{ borderBottom: '1px solid #e2e8f0', background: i % 2 === 0 ? '#fff' : '#f8fafc' }}>
                    <td style={{ padding: '12px 16px', fontWeight: 600 }}>{row.feature}</td>
                    <td style={{ padding: '12px 16px', textAlign: 'center' }}>{row.manual}</td>
                    <td style={{ padding: '12px 16px', textAlign: 'center' }}>{row.macro}</td>
                    <td style={{ padding: '12px 16px', textAlign: 'center' }}>{row.smallpdf}</td>
                    <td style={{ padding: '12px 16px', textAlign: 'center', fontWeight: 700, background: i % 2 === 0 ? '#ecfdf5' : '#dcfce7' }}>
                      {row.sheethub}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section style={{ maxWidth: 920, margin: '0 auto', padding: '56px 20px' }} id="faq">
        <h2 style={{ fontSize: 32, margin: '0 0 40px', fontWeight: 900 }}>Frequently Asked Questions</h2>

        <div style={{ display: 'grid', gap: 20 }}>
          {[
            {
              q: 'What file formats do you support?',
              a: 'We currently support PDF files. PDF is the most common format for bank statements. If your statement is in another format (JPG, PNG), you can convert it to PDF first using free tools like ILovePDF or even Google Drive.',
            },
            {
              q: 'How accurate is the data extraction?',
              a: 'We give you a check instead of a percentage. Every statement is reconciled against its own opening and closing balances: if opening balance plus money in minus money out equals the closing balance, the extraction is arithmetically proven correct. If it does not match, you get the exact difference and a warning to review those rows. Statements that do not print balances simply report "balance check unavailable" rather than guessing.',
            },
            {
              q: 'Is my bank data stored?',
              a: 'No. Your file is processed instantly and permanently deleted after conversion. We never store files. No backup, no cloud storage. Your data is yours alone.',
            },
            {
              q: 'Can I use this for tax preparation?',
              a: 'Yes! Many accountants and CPAs use SheetHub for tax prep. The extracted rows are ready to import into QuickBooks, Xero or a spreadsheet, and the balance check tells you which rows are worth a second look. Verify one statement manually before running a full batch.',
            },
            {
              q: 'What if the extraction fails?',
              a: 'Failed conversions are never charged against your free pages or paid balance. You can always download the original PDF and try again, or manually extract the data. We track failure reasons to improve accuracy.',
            },
            {
              q: 'Can I use the data in QuickBooks or Xero?',
              a: 'Yes! Download as CSV, then import directly into QuickBooks Online, Xero, or any accounting software. The column structure is compatible with standard chart of accounts formats.',
            },
            {
              q: 'How many files can I convert at once?',
              a: 'You can upload up to 30 PDF files at once and we process them sequentially. Each file converts independently, so if one fails, the others complete successfully.',
            },
            {
              q: 'What is the file size limit?',
              a: 'Each file can be up to 50MB. Most bank statements are 1-5MB, so you have plenty of room. If your PDF is larger, it might be a scanned image file (less ideal for extraction).',
            },
          ].map((item, i) => (
            <div key={i} style={{ ...card, padding: 20 }}>
              <div style={{ fontSize: 15, fontWeight: 900, marginBottom: 8, color: '#0f172a' }}>{item.q}</div>
              <div style={{ fontSize: 14, color: '#64748b', lineHeight: 1.7 }}>{item.a}</div>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section style={{ background: 'linear-gradient(180deg,#0f172a,#1e293b)', color: '#fff', padding: '56px 20px', textAlign: 'center' }}>
        <div style={{ maxWidth: 600, margin: '0 auto' }}>
          <h2 style={{ fontSize: 36, margin: '0 0 16px', fontWeight: 900 }}>Ready to Stop Manual Data Entry?</h2>
          <p style={{ fontSize: 16, color: '#cbd5e1', lineHeight: 1.6, margin: '0 0 28px' }}>
            Convert your first bank statement free. No card required. 5 pages total on the free plan.
          </p>
          <a href="/">
            <button style={{ ...btnPrimary, background: '#fff', color: '#0f172a', fontSize: 16, padding: '14px 32px' }}>
              Try SheetHub Free →
            </button>
          </a>
        </div>
      </section>

      {/* FOOTER */}
      <footer style={{ borderTop: '1px solid #e6ebf2', background: '#fff', padding: '28px 20px', fontSize: 13, color: '#64748b' }}>
        <div
          style={{
            maxWidth: 1120,
            margin: '0 auto',
            display: 'flex',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: 12,
          }}
        >
          <span>© {new Date().getFullYear()} SheetHub · Convert PDFs you own. Files used only for conversion, never stored.</span>
          <span style={{ display: 'flex', gap: 16 }}>
            <a href="/pricing" style={{ color: '#64748b' }}>
              Pricing
            </a>
            <a href="/privacy" style={{ color: '#64748b' }}>
              Privacy
            </a>
            <a href="/terms" style={{ color: '#64748b' }}>
              Terms
            </a>
          </span>
        </div>
      </footer>
    </main>
  );
}
