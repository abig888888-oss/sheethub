#!/usr/bin/env python3
"""
Query Google Search Console for pdfsheetly.vip.

Setup (one-time, manual):
  1. Google Cloud Console -> create/select a project -> enable "Search Console API"
  2. IAM & Admin -> Service Accounts -> create one -> "Create JSON key" -> download
  3. Put the JSON at  scripts/gsc_credentials.json  (gitignored)
  4. In GSC (search.google.com/search-console) -> Settings -> Users and
     permissions -> Add -> paste the service account email -> Full permission
  5. python3 scripts/gsc_report.py

Usage:
  python3 scripts/gsc_report.py              # last 28 days
  python3 scripts/gsc_report.py --days 7     # last 7 days
  python3 scripts/gsc_report.py --days 90    # last 90 days
  python3 scripts/gsc_report.py --queries    # top search queries
  python3 scripts/gsc_report.py --pages      # top pages
  python3 scripts/gsc_report.py --indexed    # index coverage check
"""
import argparse
import datetime as dt
import json
import os
import sys

SITE = "sc-domain:pdfsheetly.vip"
CRED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gsc_credentials.json")
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]


def build_service():
    if not os.path.exists(CRED_FILE):
        print(f"\n❌ 找不到凭据文件: {CRED_FILE}\n")
        print("请先完成以下步骤：")
        print("  1. Google Cloud Console 启用 Search Console API")
        print("  2. 创建 Service Account 并下载 JSON 密钥")
        print(f"  3. 把 JSON 放到 {CRED_FILE}")
        print("  4. 在 GSC 添加该 service account 邮箱（Full 权限）")
        print()
        sys.exit(1)

    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_service_account_file(CRED_FILE, scopes=SCOPES)
    return build("searchconsole", "v1", credentials=creds, cache_discovery=False)


def run_query(service, body, dimensions=None, row_limit=100):
    """Run a searchanalytics query and return rows."""
    if dimensions:
        body["dimensions"] = dimensions
    body["rowLimit"] = row_limit
    res = service.searchanalytics().query(body=body).execute()
    return res.get("rows", [])


def fmt_num(n):
    return f"{n:,}"


def report_overview(service, days):
    end = dt.date.today() - dt.timedelta(days=1)  # GSC data lags ~2 days
    start = end - dt.timedelta(days=days - 1)

    print(f"\n{'=' * 70}")
    print(f"  Search Console 报告 — {SITE}")
    print(f"  区间: {start} ~ {end}  ({days} 天)")
    print(f"{'=' * 70}\n")

    body = {
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "dimensions": [],
    }
    rows = run_query(service, body, row_limit=1)

    if not rows:
        print("  📭 该区间没有任何数据。")
        print("\n  可能原因：")
        print("    - 站点还没被 Google 索引（0 展示量 = 没有数据）")
        print("    - 数据还没回填（刚建站通常要几天）")
        print("    - 验证的域名前缀不对（应选 '域名' 类型而非 '网址前缀'）")
        return

    r = rows[0]
    clicks = r.get("clicks", 0)
    impressions = r.get("impressions", 0)
    ctr = r.get("ctr", 0) * 100
    position = r.get("position", 0)

    print("  【总览】")
    print(f"    展示量 (impressions): {fmt_num(impressions)}")
    print(f"    点击量 (clicks):     {fmt_num(clicks)}")
    print(f"    平均 CTR:            {ctr:.2f}%")
    print(f"    平均排名:            {position:.1f}")
    print()

    if impressions == 0:
        print("  ⚠️  有记录但展示量为 0 —— 站点还没进 Google 索引。")
        print("     行动：GSC → URL 检查 → 对每个页面「请求编入索引」")
        print("     同时确保 Cloudflare 没有拦截 Googlebot。")
        print()

    # 按天看趋势
    body_day = {
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "dimensions": ["date"],
    }
    daily = run_query(service, body_day, row_limit=days)
    if daily:
        print("  【按天趋势】")
        print(f"    {'日期':<14}{'展示':>8}{'点击':>8}{'排名':>8}")
        print(f"    {'-' * 38}")
        for d in daily:
            print(
                f"    {d['keys'][0]:<14}{d.get('impressions', 0):>8}{d.get('clicks', 0):>8}"
                f"{d.get('position', 0):>8.1f}"
            )
        print()


def report_queries(service, days):
    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=days - 1)
    body = {"startDate": start.isoformat(), "endDate": end.isoformat()}
    rows = run_query(service, body, dimensions=["query"], row_limit=50)

    print(f"\n  【搜索关键词 Top {len(rows)}】  {start} ~ {end}\n")
    if not rows:
        print("    📭 暂无关键词数据")
        return
    print(f"    {'关键词':<40}{'展示':>8}{'点击':>8}{'排名':>8}")
    print(f"    {'-' * 64}")
    for r in rows:
        q = r["keys"][0]
        if len(q) > 38:
            q = q[:35] + "..."
        print(
            f"    {q:<40}{r.get('impressions', 0):>8}{r.get('clicks', 0):>8}"
            f"{r.get('position', 0):>8.1f}"
        )
    print()


def report_pages(service, days):
    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=days - 1)
    body = {"startDate": start.isoformat(), "endDate": end.isoformat()}
    rows = run_query(service, body, dimensions=["page"], row_limit=30)

    print(f"\n  【落地页表现】  {start} ~ {end}\n")
    if not rows:
        print("    📭 暂无页面数据")
        return
    for r in rows:
        print(
            f"    {r['keys'][0]}\n"
            f"        展示 {r.get('impressions', 0)} | 点击 {r.get('clicks', 0)} | "
            f"CTR {r.get('ctr', 0) * 100:.1f}% | 排名 {r.get('position', 0):.1f}\n"
        )


def report_indexed(service):
    """Check which of our URLs Google actually knows about."""
    print("\n  【索引检查】\n")
    urls = [
        "https://pdfsheetly.vip/",
        "https://pdfsheetly.vip/bank-statement-to-excel",
        "https://pdfsheetly.vip/pricing",
        "https://pdfsheetly.vip/alternatives",
        "https://pdfsheetly.vip/privacy",
        "https://pdfsheetly.vip/terms",
    ]
    ok = fail = 0
    for u in urls:
        try:
            res = service.urlInspection().index().inspect(
                body={"inspectionUrl": u, "siteUrl": SITE}
            ).execute()
            idx = res.get("inspectionResult", {}).get("indexStatusResult", {})
            state = idx.get("verdict", "UNKNOWN")
            mark = "✅" if state == "PASS" else "❌"
            if state == "PASS":
                ok += 1
            else:
                fail += 1
            print(f"    {mark} {u}")
            print(f"       verdict={state}  indexingState={idx.get('indexingState', '?')}")
            if idx.get("pageFetchState"):
                print(f"       pageFetchState={idx['pageFetchState']}")
        except Exception as e:
            fail += 1
            print(f"    ⚠️  {u}")
            print(f"       {type(e).__name__}: {str(e)[:150]}")
    print(f"\n    通过 {ok} / {ok + fail}")
    if fail:
        print("    → 在 GSC 网页端对未通过的 URL 点「请求编入索引」")
    print()


def main():
    ap = argparse.ArgumentParser(description="Query GSC for pdfsheetly.vip")
    ap.add_argument("--days", type=int, default=28, help="window size in days")
    ap.add_argument("--queries", action="store_true", help="top search queries")
    ap.add_argument("--pages", action="store_true", help="top landing pages")
    ap.add_argument("--indexed", action="store_true", help="index coverage per URL")
    args = ap.parse_args()

    service = build_service()

    if args.queries:
        report_queries(service, args.days)
    elif args.pages:
        report_pages(service, args.days)
    elif args.indexed:
        report_indexed(service)
    else:
        report_overview(service, args.days)


if __name__ == "__main__":
    main()
