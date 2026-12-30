import re
from pathlib import Path

root = Path(r'D:\forcollege\wlgfjs\复习网站')
h = (root / 'index.html').read_text(encoding='utf-8')
ids = re.findall(r'id="([^"]+)"', h)
idset = set(ids)
print('ids', len(ids), 'unique', len(idset))
required = ['schedule', 'schedule-table', 'plan', 'report-bank', 'gap-fill', 'checklist', 'review', 'report-index']
required += [f'd-{d}' for d in ['1217','1218','1219','1220','1221','1222','1223','1224','1225','1226','1227','1228','1229','1230','1231','0101','0102','0103','0104','0105']]
required += [f'd-{d}-{kind}' for d in ['1217','1218','1219','1220','1221','1222','1223','1224','1225','1226','1227','1228','1229','1230','1231','0101','0102','0103','0104','0105'] for kind in ['ppt','report','summary']]
print('required ids missing:', [x for x in required if x not in idset])
print('q ids missing:', [f'q{i}' for i in range(1, 84) if f'q{i}' not in idset])
print('q id count:', len([x for x in idset if re.fullmatch(r'q\d+', x)]))
missing = []
for m in re.finditer(r'(?:href|src)="([^"]+)"', h):
    u = m.group(1).split('#')[0]
    if not u or u.startswith('http') or u.startswith('data:'):
        continue
    if not (root / u).exists():
        missing.append(u)
print('missing files:', sorted(set(missing)), len(set(missing)))
bad = []
for m in re.finditer(r'href="#([^"]+)"', h):
    if m.group(1) not in idset:
        bad.append(m.group(1))
print('bad anchors:', sorted(set(bad))[:20], len(set(bad)))
for tag in ['script', 'form', 'input', 'img', 'iframe', 'object', 'embed', 'svg', 'style']:
    print(tag, len(re.findall(r'<' + tag + r'\b', h, re.I)))
print('sections', len(re.findall(r'<section\b', h)))
for old in ['八周', '四周', '10 天保命', '56 天', 'Week 1', '复盘与考前七天']:
    print('old text', repr(old), old in h)
print('size', len(h))
