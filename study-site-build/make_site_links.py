import json
import os
import shutil
from pathlib import Path

ROOT = Path(r'D:\forcollege\wlgfjs')
SITE = ROOT / '复习网站'
CFG = json.loads((ROOT / '_build' / 'study_site_ppt.json').read_text(encoding='utf-8'))
PPT_DIR = ROOT / '课程PPT' / '2026新版PPT'
PDF_DIR = ROOT / '课程PPT' / '2026新版PPT-PDF'
OLD_DIR = ROOT / '课程PPT' / '旧版PDF'

def link(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
        return 'hardlink'
    except OSError:
        shutil.copy2(src, dst)
        return 'copy'

counts = {}
for p in CFG['ppts']:
    for kind, src_dir, ext in [('pptx', PPT_DIR, '.pptx'), ('pdf', PDF_DIR, '.pdf')]:
        src = src_dir / (p['file'] + ext)
        dst = SITE / 'files' / kind / (p['id'] + ext)
        if not src.exists():
            print('MISSING', src)
            continue
        kind_word = link(src, dst)
        counts[kind_word] = counts.get(kind_word, 0) + 1

for ch, names in CFG['old_by_chapter'].items():
    for i, name in enumerate(names, 1):
        src = OLD_DIR / name
        dst = SITE / 'files' / 'old' / f'{ch}-{i}.pdf'
        if not src.exists():
            print('MISSING', src)
            continue
        kind_word = link(src, dst)
        counts[kind_word] = counts.get(kind_word, 0) + 1

print(counts)
