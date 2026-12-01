import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Bank Statement to Excel Converter — Free PDF Table Extractor | SheetHub",
  description:
    "Convert bank statements to Excel in seconds. Automatic table detection, transaction classification, and balance validation. Free trial, no card required.",
  keywords:
    "bank statement to excel, convert bank statement pdf to spreadsheet, bank statement converter, pdf bank statement to csv, transaction extractor",
  alternates: { canonical: "https://pdfsheetly.vip/bank-statement-to-excel" },
  openGraph: {
    title: "Bank Statement to Excel Converter",
    description:
      "Turn PDF bank statements into clean Excel or CSV files with automatic table detection and quality scoring.",
    url: "https://pdfsheetly.vip/bank-statement-to-excel",
    type: "website",
  },
};

export default function BankStatementLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
