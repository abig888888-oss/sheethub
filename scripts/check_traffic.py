import re
from collections import Counter
hosts = Counter()
urls = Counter()
refs = Counter()
ips = Counter()
gclid = 0
utm = 0
total = 0
pat = re.compile(r'(\S+) - - \[(.*?)\] "(\S+) (\S+)[^"]*" (\d+) \d+ "([^"]*)" "([^"]*)"')
day = '25/Nov/2026'
for line in open('/var/log/nginx/access.log', errors='ignore'):
    if day not in line:
        continue
    m = pat.search(line)
    if not m:
        continue
    ip, ts, method, url, status, ref, ua = m.groups()
    total += 1
    ips[ip] += 1
    low = line.lower()
    if 'getsubtitlehub' in low:
        hosts['subtitle'] += 1
    elif 'pdfsheetly' in low:
        hosts['sheethub'] += 1
    else:
        hosts['other'] += 1
    if 'gclid' in url:
        gclid += 1
    if 'utm_' in url:
        utm += 1
    short = url.split('?')[0][:60]
    if '/api/' in url:
        urls['api:' + short] += 1
    else:
        urls[short] += 1
    if ref and ref != '-':
        refs[ref[:80]] += 1
print('total_today:', total)
print('hosts:', dict(hosts))
print('gclid:', gclid, 'utm:', utm)
print('top_urls:', urls.most_common(15))
print('top_refs:', refs.most_common(10))
print('top_ips:', ips.most_common(10))
