import concurrent.futures
import subprocess
import urllib.parse
import urllib.request

SITE = r'D:\forcollege\wlgfjs\复习网站'
BASE = 'https://syc13901-cyber.github.io/wlgfjs-review-2026-m7igcb/'
PROXY = 'http://127.0.0.1:7897'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY}))

files = subprocess.check_output(['git', '-C', SITE, 'ls-files', '-z']).decode('utf-8').split('\0')
files = [f for f in files if f]
print('tracked files', len(files))

def check(rel):
    url = BASE + urllib.parse.quote(rel.replace('\\', '/'), safe='/')
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'wlgfjs-remote-verify'})
    try:
        with opener.open(req, timeout=45) as r:
            return rel, r.status, r.headers.get('Content-Length'), r.headers.get('Content-Type')
    except Exception as e:
        return rel, 'ERR', str(e), None

bad = []
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for rel, st, cl, ct in ex.map(check, files):
        if st != 200:
            bad.append((rel, st, cl, ct))
print('non-200', len(bad))
for b in bad[:20]:
    print('BAD', b)

for rel in ['robots.txt', 'data/schedule.js', 'viewer.html', 'library.html', 'assets/daily-widget.js',
            'assets/daily-widget.css', 'assets/home.js', 'reports/lab02.html']:
    print(rel, check(rel)[1:])

if bad:
    raise SystemExit(1)
print('REMOTE ALL FILES OK')
