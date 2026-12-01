#!/usr/bin/env python3
"""
Submit URLs to Bing/Yandex via the IndexNow protocol.

IndexNow tells search engines "these pages changed, come look at them"
instead of waiting for the crawler to rediscover them.  Bing and Yandex
support it; Google does not (yet), but Bing's index feeds other
engines.

Two ways to submit:

  1. Key file  - place the key at the site root so the engine can fetch
                 it, then POST the URLs.
  2. Key in header - include the key in the request header.  Cheaper,
                 but the key file is what most implementations use.

The key must be served from the site root, e.g.
https://pdfsheetly.vip/<key>.txt

Usage:
  export INDEXNOW_KEY=<key>
  python3 scripts/indexnow.py                # submit the sitemap URLs
  python3 scripts/indexnow.py --all          # submit every URL in the sitemap
  python3 scripts/indexnow.py --url https://pdfsheetly.vip/new-page
"""
import argparse
import json
import os
import subprocess
import sys

SITE = os.getenv("SHEETHUB_SITE", "https://pdfsheetly.vip")
KEY = os.getenv("INDEXNOW_KEY")
ENDPOINT = "https://api.indexnow.org/indexnow"


def fetch_sitemap_urls():
    """
    Read the URLs out of the live sitemap.

    Falls back to a hardcoded list when the sitemap cannot be fetched,
    because this machine's curl gets reset by Cloudflare on some
    requests.  The list here matches the four URLs in
    frontend/src/app/sitemap.ts.
    """
    out = subprocess.run(
        [
            "curl", "-s", "--max-time", "30",
            "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
            f"{SITE}/sitemap.xml",
        ],
        capture_output=True, text=True, timeout=60,
    )
    body = out.stdout or ""

    urls = []
    for token in body.split("<"):
        if token.startswith("loc>"):
            chunk = token[4:].split("<")[0].strip()
            if chunk:
                urls.append(chunk)

    if not urls:
        print("  (sitemap not reachable, using the known URL list)")
        urls = [
            f"{SITE}/",
            f"{SITE}/bank-statement-to-excel",
            f"{SITE}/pricing",
            f"{SITE}/alternatives",
        ]
    return urls


def submit(urls, key):
    """
    POST the URL list to the IndexNow endpoint.

    Uses curl rather than urllib because this machine's Python has no
    working CA bundle, and curl is what already works here.
    """
    payload = {
        "host": SITE.replace("https://", "").replace("http://", "").strip("/"),
        "key": key,
        "keyLocation": f"{SITE}/{key}.txt",
        "urlList": urls,
    }
    out = subprocess.run(
        [
            "curl", "-s", "-X", "POST",
            "-H", "Content-Type: application/json; charset=utf-8",
            "-A", "SheetHub IndexNow/1.0",
            "-w", "\n%{http_code}",
            "--max-time", "30",
            "-d", json.dumps(payload),
            ENDPOINT,
        ],
        capture_output=True, text=True, timeout=60,
    )
    body = out.stdout or ""
    status = 0
    if "\n" in body:
        body, _, code = body.rpartition("\n")
        code = code.strip()
        status = int(code) if code.isdigit() else 0
    return status, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append", help="Submit a specific URL")
    ap.add_argument("--all", action="store_true", help="Submit every sitemap URL")
    args = ap.parse_args()

    if not KEY:
        sys.exit("Set INDEXNOW_KEY first (the key must also be served at the site root).")

    if args.url:
        urls = args.url
    elif args.all:
        urls = fetch_sitemap_urls()
        print(f"Read {len(urls)} URLs from the sitemap.")
    else:
        urls = fetch_sitemap_urls()
        print(f"Read {len(urls)} URLs from the sitemap.")

    print("\nSubmitting:")
    for u in urls:
        print(f"  {u}")

    status, body = submit(urls, KEY)
    print(f"\nIndexNow responded: HTTP {status}")
    if body:
        print(f"  {body.strip()[:400]}")

    if status in (200, 202):
        print("\nAccepted. Check Bing Webmaster Tools > IndexNow for the log.")
    elif status == 422:
        print("\n422 - the key file could not be fetched. Make sure "
              f"{SITE}/{KEY}.txt returns the key as plain text.")
    else:
        print("\nNot accepted. See https://www.indexnow.org/documentation")


if __name__ == "__main__":
    main()
