#!/usr/bin/env python3
"""
Consolidate the canonical host: www.pdfsheetly.vip -> pdfsheetly.vip.

Both hosts previously appeared in the same server_name lists, so both
served identical 200 responses and link signals split across two URLs for
the same content.  The page-level canonical tag already pointed at the
apex, but an explicit 301 makes the consolidation unambiguous for crawlers
and for scrapers that ignore canonical tags.

Two edits:
  1. Drop www from the existing server_name lines.
  2. Add a dedicated pair of www server blocks that 301 to the apex.

Idempotent: running it twice is a no-op.
"""
import re
import sys

CONF = "/etc/nginx/sites-available/sheethub"

WWW_BLOCKS = """# Canonical host: www -> apex.
#
# Both hosts used to serve identical 200 responses, which splits link
# signals across two URLs for the same content.  The page-level canonical
# tag already pointed at the apex, but an explicit 301 makes the
# consolidation unambiguous for crawlers and for anything that ignores
# canonical tags.
server {
    listen 80;
    server_name www.pdfsheetly.vip;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/html;
    }
    return 301 https://pdfsheetly.vip$request_uri;
}

server {
    listen 443 ssl;
    server_name www.pdfsheetly.vip;
    ssl_certificate /etc/letsencrypt/live/pdfsheetly.vip/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/pdfsheetly.vip/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;
    return 301 https://pdfsheetly.vip$request_uri;
}

"""


def main():
    with open(CONF) as f:
        content = f.read()

    if "Canonical host: www -> apex" in content:
        print("  already applied, nothing to do")
        return 0

    # 1. Strip www from every server_name line that lists it alongside
    #    the apex.  A line that is *only* www is left alone - we are about
    #    to add dedicated blocks for it.
    def strip_www(m):
        names = [n.strip() for n in m.group(1).split() if n.strip()]
        if "www.pdfsheetly.vip" in names and len(names) > 1:
            names = [n for n in names if n != "www.pdfsheetly.vip"]
            return "server_name " + " ".join(names) + ";"
        return m.group(0)

    content = re.sub(r"server_name ([^;]+);", strip_www, content)

    # 2. Prepend the dedicated www blocks.
    content = WWW_BLOCKS + content

    with open(CONF, "w") as f:
        f.write(content)

    print("  applied www -> apex redirect")
    return 0


if __name__ == "__main__":
    sys.exit(main())
