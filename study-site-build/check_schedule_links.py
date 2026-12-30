import re
from pathlib import Path

h = Path(r'D:\forcollege\wlgfjs\复习网站\index.html').read_text(encoding='utf-8')
s = h.split('<section id="schedule"')[1].split('<section id="report-bank"')[0]
qs = set(map(int, re.findall(r'href="#q(\d+)"', s)))
print('linked q count', len(qs))
print('unlinked', [i for i in range(1, 84) if i not in qs])
print('extra', sorted(i for i in qs if i > 83))
print('table rows with d links', len(set(re.findall(r'href="#(d-\d+)"', s.split('<a id="schedule-table">')[1].split('<a id="d-1217">')[0]))))
