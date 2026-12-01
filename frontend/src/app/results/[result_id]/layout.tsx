import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Your SheetHub Conversion Result",
  description:
    "Bank statement converted to Excel — view the extracted table, quality score, and download the spreadsheet.",
  robots: { index: false, follow: false },
};

export default function ResultLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
