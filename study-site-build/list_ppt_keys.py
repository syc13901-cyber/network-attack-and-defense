import json
from pathlib import Path

d = json.loads(Path(r'D:\forcollege\wlgfjs\_build\study_site_ppt.json').read_text(encoding='utf-8'))
for p in d['ppts']:
    print('\n' + p['id'], p.get('title'), '|', p.get('chapter'), '|', p.get('file'))
    print('   ' + ' / '.join(f"{pg}:{cap}" for pg, cap in (p.get('keys') or [])))
