import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTool } from "@/lib/tools-config";
import ToolClient from "./ToolClient";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const tool = getTool(slug);
  if (!tool) {
    // Unknown slug — keep it out of the index and send a proper 404.
    return {
      title: "Page Not Found | SheetHub",
      robots: { index: false, follow: false },
    };
  }
  const title = `${tool.h1} — Free PDF to Excel Tool | SheetHub`;
  const description = `${tool.description}. ${tool.subtitle} Free trial, no card required.`;
  return {
    title,
    description,
    keywords: tool.keywords,
    alternates: { canonical: `https://pdfsheetly.vip/tools/${slug}` },
    openGraph: {
      title,
      description,
      url: `https://pdfsheetly.vip/tools/${slug}`,
      type: "website",
    },
  };
}

export default async function ToolPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  // Only real, content-backed variants are served. Everything else 404s
  // instead of rendering a duplicate of the homepage.
  if (!getTool(slug)) {
    notFound();
  }
  return <ToolClient />;
}
