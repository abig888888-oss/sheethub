#!/usr/bin/env python3
"""
Track the external-link metrics that actually determine whether SheetHub
is gaining traction: Googlebot crawl volume and referral traffic by
source.

Run it weekly after posting on Reddit / Product Hunt / directories.

Usage:
  python3 scripts/backlink_monitor.py            # last 7 days
  python3 scripts/backlink_monitor.py --days 14
  python3 scripts/backlink_monitor.py --refs     # top referrers only
"""
import argparse
import collections
import datetime as dt
import os
import re
import subprocess
import sys

LOG = "/var/log/nginx/site_access.log"
ROTATED = [
    "/var/log/nginx/site_access.log.1",
    "/var/log/nginx/site_access.log.2.gz",
    "/var/log/nginx/site_access.log.3.gz",
    "/var/log/nginx/site_access.log.4.gz",
    "/var/log/nginx/site_access.log.5.gz",
]

# The server holding the logs.  Override with SHEETHUB_SSH_HOST.
HOST = os.getenv("SHEETHUB_SSH_HOST", "root@2.25.162.184")

# Hosts that are ours.
OUR_HOSTS = ("pdfsheetly.vip",)

# Crawlers worth separating out.
CRAWLERS = {
    "Googlebot": "google",
    "bingbot": "bing",
    "Bingbot": "bing",
    "AhrefsBot": "ahrefs",
    "SemrushBot": "semrush",
    "MJ12bot": "mj12",
    "DotBot": "dotbot",
}

# Referral sources we expect once posting starts.
EXPECTED_REFS = (
    "reddit.com",
    "old.reddit.com",
    "news.ycombinator.com",
    "producthunt.com",
    "alternativeto.net",
    "t.co",
    "twitter.com",
    "x.com",
    "linkedin.com",
    "github.com",
    "abig888888-oss.github.io",
    "lobste.rs",
    "indiehackers.com",
)

# nginx combined format plus the custom trailing fields:
#   ip - - [ts] "METHOD path proto" status bytes "referer" "user-agent" host=... gclid=... ...
LOG_LINE = re.compile(
    r"^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "
    r'"(?P<method>\S+) (?P<path>[^"]*?) [^"]*" '
    r'(?P<status>\d{3}) \S+ '
    r'"(?P<referer>[^"]*)" "(?P<ua>[^"]*)"'
)



def read_logs(days):
    """
    Pull the relevant lines off the server.

    The filtering happens server-side: only lines for our own host are
    transferred, and only those inside the date window.  The log files
    are small (~1MB total), but doing it remotely keeps the local parse
    fast and the transfer minimal.
    """
    # Date prefix the window starts at, e.g. "27/Nov/2026".
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    day_prefix = cutoff.strftime("%d/%b/%Y")

    remote = f"""
for f in {LOG} {LOG}.1 {LOG}.2.gz {LOG}.3.gz {LOG}.4.gz {LOG}.5.gz; do
  [ -f "$f" ] && zcat -f "$f" 2>/dev/null
done | grep 'host={OUR_HOSTS[0]}' | grep -E '\\[(0[1-9]|[12][0-9]|3[01])/({cutoff.strftime('%b')})/' || true
"""

    out = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", HOST, remote],
        capture_output=True, text=True, timeout=120,
    )
    if out.returncode != 0 and not out.stdout:
        print(f"  ❌ 读日志失败: {out.stderr[:200]}")
        return []

    lines = []
    for line in out.stdout.splitlines():
        m = LOG_LINE.match(line)
        if not m:
            continue
        try:
            ts = dt.datetime.strptime(m.group(2), "%d/%b/%Y:%H:%M:%S %z")
        except ValueError:
            continue
        if ts >= cutoff:
            lines.append(m)
    return lines


def host_of(line):
    """The host is carried in the log format's trailing field."""
    return line.group(0)


def analyse(lines, days):
    print(f"\n{'=' * 72}")
    print(f"  SheetHub 外链监控 — 最近 {days} 天")
    print(f"  生成于 {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'=' * 72}\n")

    if not lines:
        print("  📭 这段时间没有日志数据")
        return

    daily_crawlers = collections.defaultdict(collections.Counter)
    refs = collections.Counter()
    ref_clicks = collections.Counter()
    our_total = 0
    statuses = collections.Counter()

    for line in lines:
        status = line.group("status")
        referer = line.group("referer")
        ua = line.group("ua")
        ts = line.group("ts")

        # The SSH query already filtered to our host, so no host check here.
        our_total += 1
        statuses[status] += 1

        for name, key in CRAWLERS.items():
            if name in ua:
                daily_crawlers[key][ts[:11]] += 1
                break

        if referer and referer != "-":
            for ref in EXPECTED_REFS:
                if ref in referer:
                    refs[ref] += 1
                    break

    print(f"  总请求: {our_total}\n")

    print(f"  【状态码分布】")
    for code, n in statuses.most_common():
        print(f"    {code}  {n}")
    print()

    print(f"  【爬虫抓取量 — 按天】")
    if not daily_crawlers:
        print("    📭 没有爬虫记录")
    else:
        all_days = sorted({d for c in daily_crawlers.values() for d in c})
        header = "    " + "日期".ljust(12) + "".join(f"{k:>9}" for k in ("google", "bing"))
        print(header)
        print("    " + "-" * (12 + 18))
        for d in all_days:
            g = daily_crawlers["google"][d]
            b = daily_crawlers["bing"][d]
            mark = "  ←" if d == all_days[-1] else ""
            print(f"    {d:<12}{g:>9}{b:>9}{mark}")
    print()

    print(f"  【推荐来源 — 外链效果】")
    if not refs:
        print("    📭 没有来自外部的推荐流量")
        print()
        print("    → 这说明 Reddit / Product Hunt 还没发出去，或发了还没被抓到")
    else:
        for ref, n in refs.most_common(15):
            print(f"    {ref:<32}{n:>6} 次")
        print()
        total_ref = sum(refs.values())
        print(f"    外部推荐总计: {total_ref} 次")
        if total_ref:
            share = total_ref / our_total * 100
            print(f"    占总请求: {share:.1f}%")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--refs", action="store_true")
    args = ap.parse_args()

    print("→ 读取服务器日志...")
    lines = read_logs(args.days)
    print(f"  解析到 {len(lines)} 条匹配行")
    analyse(lines, args.days)


if __name__ == "__main__":
    main()
