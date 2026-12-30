import json
import subprocess
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(r'D:\forcollege\wlgfjs')
SITE = ROOT / '复习网站'
PDF_DIR = ROOT / '课程PPT' / '2026新版PPT-PDF'
OUT = SITE / 'assets' / 'slides'
OUT.mkdir(parents=True, exist_ok=True)

cfg = json.loads((ROOT / '_build' / 'study_site_ppt.json').read_text(encoding='utf-8'))
by_id = {p['id']: p for p in cfg['ppts']}

total = 0
rendered = 0
for p in cfg['ppts']:
    keys = p.get('keys') or []
    if not keys:
        continue
    pdf = PDF_DIR / (p['file'] + '.pdf')
    if not pdf.exists():
        print('MISSING PDF', pdf)
        continue
    pages = len(PdfReader(pdf).pages)
    for slide, caption in keys:
        total += 1
        out = OUT / f"{p['id']}-{slide}.jpg"
        if out.exists() and out.stat().st_size > 10000:
            continue
        if slide < 1 or slide > pages:
            print('BAD SLIDE', p['id'], slide, 'pages', pages)
            continue
        prefix = OUT / f"{p['id']}-{slide}"
        cmd = [
            'pdftoppm', '-f', str(slide), '-l', str(slide),
            '-jpeg', '-jpegopt', 'quality=85', '-r', '110',
            '-singlefile', str(pdf), str(prefix),
        ]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if r.returncode != 0 or not out.exists():
            print('FAIL', p['id'], slide, r.stderr.decode('utf-8', 'replace')[:300])
        else:
            rendered += 1
            print('OK', p['id'], slide, out.stat().st_size)

print(f'DONE total={total} rendered={rendered}')
