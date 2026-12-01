import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Pricing — PDF to Excel Plans | SheetHub",
  description:
    "Free trial: 5 pages, no card required. Starter $12 for 600 pages, Pro $29 for 2500 pages, Lifetime $99 for 4000 pages. Convert bank statements and PDFs to Excel.",
  keywords:
    "pdf to excel pricing, bank statement converter price, pdf table extraction cost, convert pdf to spreadsheet price",
  alternates: { canonical: "https://pdfsheetly.vip/pricing" },
  openGraph: {
    title: "Pricing — PDF to Excel Plans | SheetHub",
    description:
      "Start free with 5 pages. Pay only for what you convert. No subscription required.",
    url: "https://pdfsheetly.vip/pricing",
    type: "website",
  },
};

export default function PricingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
