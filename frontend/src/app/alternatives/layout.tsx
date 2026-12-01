import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "SheetHub vs Tabula, Parsio & Google Drive — PDF to Excel Comparison | SheetHub",
  description:
    "Honest comparison of SheetHub against Tabula, Parsio, Docparser and Google Drive for extracting tables from PDF bank statements and invoices.",
  keywords:
    "tabula alternative, parsio alternative, docparser alternative, pdf table extraction comparison, best pdf to excel tool",
  alternates: { canonical: "https://pdfsheetly.vip/alternatives" },
  openGraph: {
    title: "SheetHub vs Tabula, Parsio & Google Drive",
    description:
      "A straight comparison of the best PDF-to-Excel tools, including where free options fall short.",
    url: "https://pdfsheetly.vip/alternatives",
    type: "website",
  },
};

export default function AlternativesLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
