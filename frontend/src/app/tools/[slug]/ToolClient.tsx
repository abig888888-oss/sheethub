"use client";

import { useParams } from "next/navigation";
import { getTool } from "@/lib/tools-config";
import Home from "@/app/page";

export default function ToolClient() {
  const params = useParams();
  const slug = params.slug as string;
  const tool = getTool(slug);

  if (!tool) {
    return (
      <div style={{ maxWidth: 1120, margin: "0 auto", padding: "56px 20px", textAlign: "center" }}>
        <h1 style={{ fontSize: 32, fontWeight: 900, marginBottom: 12 }}>Tool not found</h1>
        <p style={{ color: "#64748b" }}>The tool "{slug}" does not exist.</p>
        <a href="/" style={{ color: "#0f172a", textDecoration: "underline", marginTop: 20, display: "inline-block" }}>
          ← Back to home
        </a>
      </div>
    );
  }

  return (
    <Home
      toolOverride={{
        slug: tool.slug,
        h1: tool.h1,
        subtitle: tool.subtitle,
        keywords: tool.keywords,
        features: tool.features,
      }}
    />
  );
}
