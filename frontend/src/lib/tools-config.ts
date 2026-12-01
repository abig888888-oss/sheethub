/**
 * Long-tail landing page variants for SheetHub.
 *
 * IMPORTANT — why there is only one entry:
 *
 * An earlier version of this file listed eight slugs (pdf-to-excel,
 * invoice-parser, receipt-scanner, expense-report-to-excel, csv-converter,
 * transaction-extractor, pdf-table-to-spreadsheet, ...).  Every one of them
 * rendered the *homepage* with a different H1 — they shared identical body
 * copy.  Two problems with that:
 *
 *   1. Duplicate content.  Google treats near-identical landing pages as
 *      doorway pages: they either stay out of the index or drag the whole
 *      domain's rankings down.
 *   2. False advertising.  The product does not parse invoices, does not
 *      scan receipts (no OCR, no image input) and does not clean CSV data.
 *      Promising features that do not exist is a trust problem and, for the
 *      invoice/receipt pages, a refund risk.
 *
 * The strategy is now the one from the market research: win ONE high-intent
 * long-tail keyword with real, unique content, rather than spreading thin
 * across eight that cannot rank.
 *
 * `/bank-statement-to-excel` has its own page component
 * (src/app/bank-statement-to-excel/page.tsx) with genuine long-form copy.
 *
 * To add a new variant later, give it a dedicated page component with
 * unique copy — do not re-add entries that just re-use the homepage.
 */

export const TOOLS = [
  {
    slug: "bank-statement-to-excel",
    title: "Bank Statement to Excel",
    description:
      "Convert bank statement PDFs to Excel with an automatic balance check. Works with Chase, BofA, Wells Fargo, Citi and 50+ banks.",
    keywords:
      "bank statement to excel, convert bank statement to excel, bank statement pdf to excel, pdf bank statement to spreadsheet",
    h1: "Convert Bank Statements to Excel",
    subtitle:
      "Upload your Chase, BofA, Wells Fargo, or Citi statement. Get a balance-verified Excel file in seconds.",
    features: [
      "✓ Works with 50+ banks",
      "✓ Balance verified against statement totals",
      "✓ Detects Debit/Credit columns correctly",
      "✓ CSV + XLSX export",
    ],
  },
];

export function getTool(slug: string) {
  return TOOLS.find((t) => t.slug === slug) || null;
}

export function getAllTools() {
  return TOOLS;
}
