import { MetadataRoute } from "next";
import fs from "fs";
import path from "path";

/**
 * Sitemap for SheetHub.
 *
 * Only pages with unique, substantive content are listed.
 *
 * The previous sitemap listed seven /tools/[slug] variants
 * (pdf-to-excel, invoice-parser, receipt-scanner, ...) plus their
 * root-level equivalents — eleven URLs in total.  Each of those rendered
 * the homepage with a swapped H1, so they were near-duplicate doorway pages
 * that Google is likely to ignore at best and penalise at worst.  They have
 * been removed from both the sitemap and the /tools/[slug] route (which now
 * returns a real 404 for unknown slugs).
 *
 * The strategy is to win one high-intent keyword
 * ("bank statement to excel") with real long-form content rather than
 * spreading thin across eight that cannot rank.
 */

/**
 * `lastModified` should reflect when the page content actually last
 * changed — not when the build ran.  A build-time `new Date()` freezes the
 * timestamp into the static file, so Google stops seeing updates the moment
 * you edit a page.  We read the source file's mtime instead.
 */
function sourceMtime(relPath: string): Date {
  try {
    const abs = path.join(process.cwd(), "src", "app", relPath);
    return fs.statSync(abs).mtime;
  } catch {
    // Fall back to build time if the source cannot be read.
    return new Date();
  }
}

const BASE = "https://pdfsheetly.vip";

type Entry = {
  route: string;
  changeFrequency: "daily" | "weekly" | "monthly";
  priority: number;
  source: string;
};

const PAGES: Entry[] = [
  { route: "/", changeFrequency: "weekly", priority: 1.0, source: "page.tsx" },
  {
    route: "/bank-statement-to-excel",
    changeFrequency: "weekly",
    priority: 0.95,
    source: "bank-statement-to-excel/page.tsx",
  },
  {
    route: "/pricing",
    changeFrequency: "monthly",
    priority: 0.9,
    source: "pricing/page.tsx",
  },
  {
    route: "/alternatives",
    changeFrequency: "monthly",
    priority: 0.8,
    source: "alternatives/page.tsx",
  },
];

export default function sitemap(): MetadataRoute.Sitemap {
  return PAGES.map((p) => ({
    url: `${BASE}${p.route}`,
    lastModified: sourceMtime(p.source),
    changeFrequency: p.changeFrequency,
    priority: p.priority,
  }));
}
