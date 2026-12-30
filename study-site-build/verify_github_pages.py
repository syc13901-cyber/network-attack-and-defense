import concurrent.futures
import re
import urllib.parse
import urllib.request

BASE = 'https://syc13901-cyber.github.io/wlgfjs-review-2026-m7igcb/'
PROXY = 'http://127.0.0.1:7897'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY}))

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with opener.open(req, timeout=45) as r:
        return r.status, r.headers.get('Content-Type'), r.read()

status, ctype, body = get(BASE)
html = body.decode('utf-8', errors='replace')
print('index', status, ctype, len(body), 'title=', re.search(r'<title>(.*?)</title>', html).group(1))
print('noindex=', 'noindex' in html, 'personal=', ('陈思妍' in html or '2023141420127' in html), 'old schedule text=', ('八周' in html or '10 天保命' in html))

# Check robots
rr = get(BASE + 'robots.txt')
print('robots', rr[0], rr[2][:80].decode('utf-8', errors='replace').replace('\n', ' | '))

# Resolve all relative href/src targets to GitHub Pages URLs
paths = set()
for m in re.finditer(r'(?:href|src)="([^"]+)"', html):
    v = m.group(1)
    if v.startswith('#') or v.startswith('http') or v.startswith('data:') or v.startswith('mailto:'):
        continue
    v = v.split('#')[0]
    if v in ('', '/'):
        continue
    paths.add(urllib.parse.urljoin(BASE, v))
print('unique asset urls', len(paths))

def head(url):
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with opener.open(req, timeout=45) as r:
            return url, r.status, r.headers.get('Content-Type'), r.headers.get('Content-Length')
    except Exception as e:
        return url, 'ERR', str(e), None

bad = []
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for url, st, ct, cl in ex.map(head, sorted(paths)):
        if st != 200:
            bad.append((url, st, ct))
print('non-200 count', len(bad))
for b in bad[:20]:
    print('BAD', b)
print('sample', [(u.split('/wlgfjs-review-2026-m7igcb/')[-1], list(head(u))[1:]) for u in sorted(paths)[:3]])
