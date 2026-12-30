import html
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(r'D:\forcollege\wlgfjs')
BUILD = ROOT / '_build'
PLAN = ROOT / '90+备考'
SITE = ROOT / '复习网站'

sys.path.insert(0, str(BUILD / 'pylib'))
from markdown_it import MarkdownIt

md = MarkdownIt('commonmark', {'html': True, 'linkify': False, 'typographer': False})
md.enable('table')
md.enable('strikethrough')

REPORT_TITLES = {
    'lab01': '子域名收集',
    'lab02': '端口扫描',
    'lab03': 'MD5 碰撞',
    'lab04': 'SQL 注入',
    'lab05': 'XSS 攻击',
    'lab06': '文件上传 / WebShell',
    'lab07': '栈溢出 L1–L4',
    'lab08': 'Shellcode 编写',
    'lab10': '永恒之蓝',
    'lab11': '竞态条件（TOCTOU）',
    'lab12': 'TCP/IP 攻击',
    'lab13': 'DNS 欺骗',
}

DANGEROUS = r'<(/?)(script|form|input|iframe|object|embed|img|svg|style|link|meta|base)\b'


def safe_html(out):
    out = re.sub(r'(<table\b.*?</table>)', r'<div class="table-wrap">\1</div>', out, flags=re.S)
    out = re.sub(DANGEROUS, r'&lt;\1\2', out, flags=re.I)
    out = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', out)
    out = re.sub(r'<a href="(files/[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', out)
    return out


def rewrite_links(fragment):
    def day_link(m):
        digits, kind = m.group(1), (m.group(2) or '').lower()
        month, day_num = int(digits[:2]), int(digits[2:])
        year = 2026 if month == 12 else 2027
        iso = date(year, month, day_num).isoformat()
        frag = {
            'summary': '#teacherTitle',
            'ppt': '#pptTitle',
            'report': '#reportTitle',
            'tasks': '#today-task-window',
        }.get(kind, '')
        return 'href="index.html?date=' + iso + frag + '"'

    fragment = re.sub(r'href="#d-(\d{4})(?:-([a-z]+))?"', day_link, fragment)
    fragment = re.sub(r'href="#([^"]+)"', r'href="library.html#\1"', fragment)

    def pdf(m):
        url = 'viewer.html?pdf=' + m.group(1)
        if m.group(2):
            url += '&amp;page=' + m.group(2)
        return 'href="' + url + '"'

    fragment = re.sub(r'href="files/pdf/(p\d+)\.pdf(?:#page=(\d+))?"', pdf, fragment)
    fragment = re.sub(
        r'href="files/old/([A-Za-z0-9_-]+)\.pdf"',
        lambda m: 'href="viewer.html?old=' + m.group(1) + '"',
        fragment,
    )
    fragment = re.sub(
        r'href="files/reports/(lab\d+)\.md"',
        lambda m: 'href="viewer.html?report=' + m.group(1) + '"',
        fragment,
    )
    return fragment


def render_block(text):
    return rewrite_links(safe_html(md.render(text)))


def render_inline(text):
    return rewrite_links(safe_html(md.renderInline(text)))


SCHEDULE = (PLAN / '01_12月17日-1月5日_20天冲刺日程.md').read_text(encoding='utf-8')
START = date(2026, 12, 17)

parts = re.split(r'(?=<a id="d-\d+"></a>)', SCHEDULE)
days = []

for part in parts:
    m = re.match(r'<a id="(d-\d+)"></a>\s*\n### (.+)\n', part)
    if not m:
        continue
    anchor, heading = m.group(1), m.group(2).strip()
    rest = part[m.end():]

    hm = re.match(r'\d+\s*月\s*\d+\s*日（([^）]+)）\s*·\s*(D-\d+)\s*·\s*Day\s*(\d+)\s*—\s*(.+)', heading)
    if not hm:
        raise SystemExit('cannot parse day heading: ' + heading)
    weekday, countdown, day_no, title = hm.groups()
    day_no = int(day_no)

    meta_m = re.search(r'^\*\*([^*\n]+)\*\*', rest, flags=re.M)
    if not meta_m:
        raise SystemExit('no meta line in ' + anchor)
    meta = meta_m.group(1).strip()
    kind = meta.split(' · ')[0].strip()
    hours_m = re.search(r'约\s*([0-9.]+h)', meta)
    hours = hours_m.group(1) if hours_m else ''

    matches = list(re.finditer(r'^####\s+(.+?)\s*$', rest, flags=re.M))
    sections = {}
    for i, sm in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(rest)
        content = rest[sm.end():end].strip()
        content = re.sub(r'<a id="[^"]+"></a>\s*', '', content)
        content = re.sub(r'\n---\s*$', '', content).strip()
        sections[sm.group(1).strip()] = content

    for need in ['PPT 重点', '实验报告', '出题老师总结', '今日任务']:
        if need not in sections:
            raise SystemExit(f'{anchor} missing section {need}')

    task_md = sections['今日任务']
    acceptance = ''
    am = re.search(r'\*\*今日验收\*\*[：:]\s*(.*)', task_md, flags=re.S)
    if am:
        acceptance = am.group(1).strip()
        task_md = task_md[:am.start()].strip()
    task_texts = [t.strip() for t in re.findall(r'^\s*-\s*☐\s*(.+)$', task_md, flags=re.M)]
    if not task_texts:
        raise SystemExit(f'{anchor} has no task items')

    d = START + timedelta(days=day_no - 1)
    if (d.month, d.day) != tuple(map(int, re.search(r'(\d+)\s*月\s*(\d+)\s*日', heading).groups())):
        raise SystemExit('date mismatch for ' + anchor)

    days.append({
        'day': day_no,
        'anchor': anchor,
        'date': d.isoformat(),
        'weekday': weekday,
        'countdown': countdown,
        'title': title.strip(),
        'meta': meta,
        'kind': kind,
        'hours': hours,
        'summary_html': render_block(sections['出题老师总结']),
        'ppt_html': render_block(sections['PPT 重点']),
        'report_html': render_block(sections['实验报告']),
        'tasks': [render_inline(t) for t in task_texts],
        'acceptance_html': render_inline(acceptance) if acceptance else '',
    })

if len(days) != 20:
    raise SystemExit(f'expected 20 days, got {len(days)}')
if days[0]['date'] != '2026-12-17' or days[-1]['date'] != '2027-01-05':
    raise SystemExit('schedule date range mismatch')

ppt_cfg = json.loads((BUILD / 'study_site_ppt.json').read_text(encoding='utf-8'))
ppt_meta = {
    p['id']: {'title': p['title'], 'file': p['file']}
    for p in ppt_cfg['ppts']
}

schedule_data = {
    'start': days[0]['date'],
    'end': days[-1]['date'],
    'timezone': 'Asia/Shanghai',
    'pptMeta': ppt_meta,
    'reportMeta': REPORT_TITLES,
    'days': days,
}
data_dir = SITE / 'data'
data_dir.mkdir(exist_ok=True)
(data_dir / 'schedule.js').write_text(
    'window.DAILY_SCHEDULE = ' + json.dumps(schedule_data, ensure_ascii=False, separators=(',', ':')) + ';\n',
    encoding='utf-8',
)

# ---- report reader pages (HTML for the viewer iframe) ----
reports_dir = SITE / 'reports'
reports_dir.mkdir(exist_ok=True)
source_reports = SITE / 'files' / 'reports'

for src in sorted(source_reports.glob('lab*.md')):
    lab = src.stem
    text = src.read_text(encoding='utf-8')
    # MarkItDown records the report's screenshots as data-URI placeholders; hide the broken images.
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    body = render_block(text)
    title = html.escape(REPORT_TITLES.get(lab, lab))
    note = ''
    if lab == 'lab07':
        note = '<p class="report-note">注：这份报告的封面/页首标题误写为 upload 靶场，正文实际是缓冲区溢出 L1–L4。</p>'
    doc = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>{title} · 实验报告</title>
  <link rel="stylesheet" href="../assets/report.css">
</head>
<body>
  <header class="report-head">
    <div class="report-kicker">实验报告原文</div>
    <h1>{title}</h1>
    {note}
  </header>
  <article class="report-doc">
    {body}
  </article>
</body>
</html>
'''
    (reports_dir / f'{lab}.html').write_text(doc, encoding='utf-8')

print('days', len(days), 'reports', len(list(reports_dir.glob('lab*.html'))))
print('schedule data bytes', (data_dir / 'schedule.js').stat().st_size)

# ---- the daily home page ----
index_html = '''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <meta name="description" content="网络攻防技术期末复习 · 今日学习">
  <title>今日学习 · 网络攻防技术</title>
  <link rel="stylesheet" href="assets/daily.css">
  <link rel="stylesheet" href="assets/daily-widget.css">
  <link rel="stylesheet" href="assets/study-tools.css">
</head>
<body class="daily-page">
  <header class="daily-topbar">
    <div class="daily-topbar-inner">
      <a class="daily-brand" href="./">
        <span class="daily-mark" aria-hidden="true">攻</span>
        <span>
          <strong>网络攻防技术</strong>
          <small>每日复习 · 90+ 冲刺</small>
        </span>
      </a>
      <nav class="daily-nav" aria-label="站内导航">
        <a href="library.html#schedule">20天日程</a>
        <a href="library.html">完整资料库</a>
        <a href="moim.html" id="navMoim">moim 新资料</a>
        <a href="source-reading.html" id="navSourceReading">源码关键行</a>
        <a href="https://github.com/syc13901-cyber/network-attack-and-defense" target="_blank" rel="noopener">实验源代码 ↗</a>
      </nav>
      <span class="daily-topbar-spacer"></span>
      <span class="daily-topbar-date" id="topbarDate"></span>
    </div>
  </header>

  <main class="daily-main" id="dailyMain" aria-live="polite">
    <div class="daily-loading">正在载入今日学习内容…</div>
  </main>

  <footer class="daily-footer">网络攻防技术 · 个人备考网站 · 完整课件与旧版资料都在 <a href="library.html">资料库</a></footer>
  <noscript><div class="daily-main"><div class="daily-error">需要启用 JavaScript 才能显示当天学习内容。</div></div></noscript>

  <script src="assets/vendor/marked.umd.js"></script>
  <script src="assets/vendor/purify.min.js"></script>
  <script src="data/schedule.js"></script>
  <script src="assets/daily-widget.js"></script>
  <script src="assets/study-tools.js"></script>
  <script src="assets/home.js"></script>
</body>
</html>
'''
(SITE / 'index.html').write_text(index_html, encoding='utf-8')

# ---- the PDF / report reader page (same task widget on top) ----
viewer_html = '''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>文件阅读 · 网络攻防技术</title>
  <link rel="stylesheet" href="assets/daily-widget.css">
  <link rel="stylesheet" href="assets/viewer.css">
  <link rel="stylesheet" href="assets/study-tools.css">
</head>
<body class="viewer-page">
  <header class="viewer-topbar">
    <a class="viewer-back" href="./">← 返回学习计划</a>
    <div class="viewer-title" id="viewerTitle">正在载入…</div>
    <span class="viewer-hint">今日任务在悬浮窗</span>
  </header>
  <div class="pdf-toolbar" id="pdfToolbar" hidden aria-label="PDF 阅读工具栏">
    <button type="button" id="pdfPrev" class="pdf-tool-btn" title="上一页">‹ 上一页</button>
    <label class="pdf-page-field">第 <input type="number" id="pdfPageInput" value="1" min="1" inputmode="numeric" aria-label="页码"> / <span id="pdfPageCount">…</span> 页</label>
    <button type="button" id="pdfNext" class="pdf-tool-btn" title="下一页">下一页 ›</button>
    <span class="pdf-tool-pipe" aria-hidden="true"></span>
    <button type="button" id="pdfZoomOut" class="pdf-tool-btn pdf-icon-btn" title="缩小" aria-label="缩小">−</button>
    <span id="pdfZoomLabel" class="pdf-zoom-label">100%</span>
    <button type="button" id="pdfZoomIn" class="pdf-tool-btn pdf-icon-btn" title="放大" aria-label="放大">+</button>
    <button type="button" id="pdfFit" class="pdf-tool-btn" title="页面宽度适应窗口">适合宽度</button>
    <span id="pdfHint" class="pdf-tool-hint">选中文字可高光或加入笔记本</span>
  </div>
  <main class="viewer-main" id="viewerMain">
    <div class="viewer-loading" id="viewerLoading">正在载入文件…</div>
  </main>
  <script src="assets/vendor/marked.umd.js"></script>
  <script src="assets/vendor/purify.min.js"></script>
  <script src="data/schedule.js"></script>
  <script src="assets/daily-widget.js"></script>
  <script src="assets/study-tools.js"></script>
  <script src="assets/viewer.js"></script>
</body>
</html>
'''
(SITE / 'viewer.html').write_text(viewer_html, encoding='utf-8')
print('wrote index.html, viewer.html')
