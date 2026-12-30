import html
import json
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(r'D:\forcollege\wlgfjs')
BUILD = ROOT / '_build'
REVIEW = ROOT / '期末复习'
PLAN = ROOT / '90+备考'
SITE = ROOT / '复习网站'
PPT_DIR = ROOT / '课程PPT' / '2026新版PPT'
PDF_DIR = ROOT / '课程PPT' / '2026新版PPT-PDF'
OLD_PDF_DIR = ROOT / '课程PPT' / '旧版PDF'

sys.path.insert(0, str(BUILD / 'pylib'))
from markdown_it import MarkdownIt
from pypdf import PdfReader

CFG = json.loads((BUILD / 'study_site_ppt.json').read_text(encoding='utf-8'))
PPTS = CFG['ppts']
BY_ID = {p['id']: p for p in PPTS}
OLD = CFG['old_by_chapter']
OLD_ALIAS = {}
for chapter_key, names in OLD.items():
    for i, name in enumerate(names, 1):
        OLD_ALIAS[name] = f'files/old/{chapter_key}-{i}.pdf'

PAGE_COUNTS = {}
for p in PPTS:
    pdf = PDF_DIR / (p['file'] + '.pdf')
    PAGE_COUNTS[p['id']] = len(PdfReader(pdf).pages) if pdf.exists() else 0


def esc(value):
    return html.escape(str(value), quote=True)


def q(rel):
    return urllib.parse.quote(rel, safe='/')


def render_md(text):
    md = MarkdownIt('commonmark', {'html': True, 'linkify': False, 'typographer': False})
    md.enable('table')
    md.enable('strikethrough')
    out = md.render(text)
    out = re.sub(r'(<table\b.*?</table>)', r'<div class="table-wrap">\1</div>', out, flags=re.S)
    # Notes contain HTML attack payloads; malformed fences must never become live markup.
    out = re.sub(
        r'<(/?)(script|form|input|iframe|object|embed|img|svg|style|link|meta|base)\b',
        r'&lt;\1\2',
        out,
        flags=re.I,
    )
    out = re.sub(
        r'<a href="(https?://[^"]+)"',
        r'<a href="\1" target="_blank" rel="noopener"',
        out,
    )
    out = re.sub(
        r'<a href="(files/[^"]+)"',
        r'<a href="\1" target="_blank" rel="noopener"',
        out,
    )
    return out


def read_doc(name, strip_h1=True):
    text = (REVIEW / name).read_text(encoding='utf-8')
    if strip_h1:
        text = re.sub(r'^# .*\n', '', text, count=1)
    return text


def read_plan_doc(name):
    text = (PLAN / name).read_text(encoding='utf-8')
    text = re.sub(r'^# .*\n', '', text, count=1)
    return text


def read_schedule_overall():
    """The library keeps only the 20-day overview table; daily detail lives in the daily page."""
    raw = (PLAN / '01_12月17日-1月5日_20天冲刺日程.md').read_text(encoding='utf-8')
    raw = re.sub(r'^# .*\n', '', raw, count=1)
    head = raw.split('\n## 每日学习内容', 1)[0].rstrip()
    tail = ''
    m = re.search(r'\n## 最后提醒\s*\n', raw)
    if m:
        tail = raw[m.start():].strip()
    text = head + ('\n\n' + tail if tail else '')
    text = text.replace('> 今天：**12 月 17 日（周四）**', '> 计划：**12 月 17 日（周四）**')
    text = text.replace(
        '## 总日程表（点击跳转）',
        '> 每天的具体学习内容请点下方日期进入 [当日学习计划](index.html)；在学习计划页顶部可以自行切换日期。\n\n## 总日程表（点日期进入当日学习计划）',
        1,
    )
    return text


def route_schedule_day_links(doc):
    def day_link(m):
        digits, kind = m.group(1), (m.group(2) or '').lower()
        mm, dd = int(digits[:2]), int(digits[2:])
        year = 2026 if mm == 12 else 2027
        iso = date(year, mm, dd).isoformat()
        frag = {
            'summary': '#teacherTitle',
            'ppt': '#pptTitle',
            'report': '#reportTitle',
            'tasks': '#today-task-window',
        }.get(kind, '')
        return 'href="index.html?date=' + iso + frag + '"'

    return re.sub(r'href="#d-(\d{4})(?:-([a-z]+))?"', day_link, doc)


def route_viewer_links(doc):
    """All PDFs and lab reports open in the viewer page (which keeps the task widget)."""
    def pdf(m):
        url = 'viewer.html?pdf=' + m.group(1)
        if m.group(2):
            url += '&amp;page=' + m.group(2)
        return 'href="' + url + '"'

    doc = re.sub(r'href="files/pdf/(p\d+)\.pdf(?:#page=(\d+))?"', pdf, doc)
    doc = re.sub(
        r'href="files/old/([A-Za-z0-9_-]+)\.pdf"',
        lambda m: 'href="viewer.html?old=' + m.group(1) + '"',
        doc,
    )
    doc = re.sub(
        r'href="files/reports/(lab\d+)\.md"',
        lambda m: 'href="viewer.html?report=' + m.group(1) + '"',
        doc,
    )
    return doc


# ---------- components ----------
def summary_html(items):
    lis = ''.join(f'<li>{item}</li>' for item in items)
    return f'<div class="chapter-summary"><span class="summary-label">总览</span><ul>{lis}</ul></div>'


def ppt_urls(ppt):
    return q(f'files/pdf/{ppt["id"]}.pdf'), q(f'files/pptx/{ppt["id"]}.pptx')


def ppt_card(ppt):
    pdf_url, pptx_url = ppt_urls(ppt)
    keys = ppt.get('keys') or []
    core = bool(ppt.get('core'))
    cls = 'ppt-card is-core' if core else 'ppt-card'
    num = ppt['id'][1:]
    badges = ''
    if core:
        badges += '<span class="badge badge-core">核心</span>'
    else:
        label = '扩展' if ppt['id'] == 'p07' else ppt.get('chapter', '')
        if label:
            badges += f'<span class="badge badge-soft">{esc(label)}</span>'

    slides = []
    for page, caption in keys:
        src = 'assets/slides/' + q(f'{ppt["id"]}-{page}.jpg')
        href = pdf_url + f'#page={page}'
        slides.append(
            f'<a class="slide-thumb" href="{href}" target="_blank" rel="noopener" '
            f'data-caption="{esc(caption)}" aria-label="第 {page} 页：{esc(caption)}">'
            f'<img loading="lazy" decoding="async" src="{src}" alt="{esc(caption)}">'
            f'<span class="slide-body"><span class="slide-num">P{page:02d}</span>'
            f'<span class="slide-cap">{esc(caption)}</span></span></a>'
        )
    slides_html = (
        f'<div class="slide-grid">{"".join(slides)}</div>'
        if slides else
        '<p class="ppt-none">本课件未选关键页，请直接打开完整 PDF。</p>'
    )

    return (
        f'<article class="{cls}" data-ppt="{ppt["id"]}">'
        '<div class="ppt-top">'
        '<div class="ppt-meta">'
        f'<div class="ppt-kicker">PPT {esc(num)} {badges}'
        f'<span>· {PAGE_COUNTS[ppt["id"]]} 页 · {len(keys)} 个关键页</span></div>'
        f'<h3 class="ppt-title">{esc(ppt["title"])}</h3>'
        f'<p class="ppt-file">{esc(ppt["file"])}.pptx</p>'
        '</div>'
        '<div class="ppt-actions">'
        f'<a class="btn btn-primary" href="{pdf_url}" target="_blank" rel="noopener">PDF 预览</a>'
        f'<a class="btn" href="{pptx_url}" target="_blank" rel="noopener">打开 PPTX</a>'
        '</div>'
        '</div>'
        f'{slides_html}'
        '</article>'
    )


def old_label(filename):
    stem = filename[:-4] if filename.lower().endswith('.pdf') else filename
    parts = stem.split('-')
    if len(parts) >= 3 and parts[0].isdigit():
        return parts[1] + ' · ' + '-'.join(parts[2:])
    return stem


def old_docs_html(keys):
    if not keys:
        return ''
    links = []
    for name in keys:
        href = q(OLD_ALIAS[name])
        links.append(f'<a href="{href}" target="_blank" rel="noopener" title="{esc(name)}">{esc(old_label(name))}</a>')
    return '<div class="ppt-foot"><span>旧版对照：</span>' + ' <span>·</span> '.join(links) + '</div>'


def ppt_panel(ppt_ids, old_keys):
    cards = ''.join(ppt_card(BY_ID[pid]) for pid in ppt_ids)
    old = old_docs_html(old_keys)
    return (
        '<div class="ppt-panel">'
        '<div class="ppt-panel-head"><h3>本章课件</h3>'
        '<p>点缩略图看关键页；点按钮可打开完整 PDF 或 PPTX。红色左边框标出提纲核心课件。</p></div>'
        f'{cards}{old}</div>'
    )


def section_html(section_id, kicker, title, desc, body_html='', summary=None, ppt_ids=None, old_keys=None, detail_label='分 · 详细讲义'):
    parts = [
        f'<section id="{section_id}" class="section">',
        '<div class="section-head">',
        f'<div class="section-kicker">{esc(kicker)}</div>',
        f'<h2>{esc(title)}</h2>',
        f'<p class="section-desc">{esc(desc)}</p>',
        '</div>',
    ]
    if summary:
        parts.append(summary_html(summary))
    if ppt_ids:
        parts.append(ppt_panel(ppt_ids, old_keys or []))
    if body_html:
        if detail_label:
            parts.append(f'<div class="detail-divider"><span>{esc(detail_label)}</span></div>')
        parts.append(body_html)
    parts.append('</section>')
    return '\n'.join(parts)


# ---------- build content ----------
SUMMARIES = {
    'plan': [
        '<strong>90+ 能力模型</strong>：目标不是多学，而是把该拿的分零失误——选择 19–20、简答 36–39、综合 35–38。',
        '<strong>能力四层</strong>：L1 识记 → L2 机制 → L3 代码/计算 → L4 综合表达；第 4/5/7 章必须到 L4。',
        '<strong>覆盖矩阵</strong>：12 个实验报告能原题复现哪些考点，以及报告没有覆盖的 ret2libc、环境变量攻击、第1章模型、IP 欺骗、九种提权等盲区。',
    ],
    'schedule': [
        '<strong>12.17 → 1.5 共 20 天</strong>：这里只保留总日程表；点日期或当天主线，进入对应的“每日学习计划”，计划页顶部可以任意切换日期。',
        '普通日约 7–8h；<strong>12.22–12.26 每天只排 2.5–3h 轻量日</strong>；1.2–1.4 三套模拟；1.5 考试日。',
        '内容总量不删：全部章节、15 个 PPT / 97 张关键页、12 个实验报告、83 道原题、摸底 + 3 套模拟、全考点自测与出题老师总结。',
    ],
    'report-bank': [
        '<strong>83 道报告原题</strong>：覆盖 lab01–lab13（无 lab09），按“报告原题 / 报告观察 / 原题变式”标注。',
        '重点：SYN/FIN 扫描、SQLi、XSS/CSRF/CSP、栈溢出 L1–L4、Shellcode、TOCTOU、TCP 攻击、DNS 缓存中毒。',
        '用法：先遮答案口述，再看答案；标 ★★★ 的 66 道必须能脱稿复述评分点。',
    ],
    'gap-fill': [
        '<strong>ret2libc</strong>：NX 为什么挡不住、32/64 位栈布局、地址计算、GDB 命令、mini-lab 与自检题。',
        '<strong>环境变量攻击</strong>：动态链接器 / PATH / 外部库 / getenv 四类；AT_SECURE、secure_getenv、Set-UID 防御。',
        '这两个模块没有实验报告或实验报告覆盖不足，但老师明确把“软件缺陷防御与 ret2libc”列为重点。',
    ],
    'checklist': [
        '<strong>全考点脱稿清单</strong>：按 7 章逐条自测，每条 30–60 秒，能完整口述/写关键词才打勾。',
        '90+ 标准：核心第 4/5/7 章全勾，其余章节至少 80%；每隔两周填一次自测记录。',
        '最后附 10 道“我能不能上 90”终极抽查题——90 秒讲不清就回到对应模块。',
    ],
    'review': [
        '<strong>错题本六类归因</strong>：概念 / 机制 / 代码 / 计算 / 记忆 / 表达；只记错因和下一次识别信号。',
        '<strong>检查点复盘</strong>（12.21 / 12.26 / 12.29 / 1.1 / 1.4）与<strong>模拟卷复盘 SOP</strong>：先看失分结构，再回头补弱。',
        '<strong>20 天打卡摘要</strong>、考试当天 120 分钟流程、考场红线与考前自查。',
    ],
    'report-index': [
        'markitdown 0.1.9 已把全部实验报告转为 Markdown，保存在 <code>实验报告提取/</code>；原始报告未改动。',
        '每份报告的“作业题目 → 任务 → 有趣观察 → 心得”阅读顺序，以及报告覆盖缺口一页看清。',
    ],
    'web': [
        '<strong>XSS</strong>：反射/存储/DOM 三类、同源策略、窃取 Cookie、输出编码 + CSP + HttpOnly。',
        '<strong>SQL 注入</strong>：三条件、四类（联合/报错/布尔/时间）、注入步骤、暴库、参数化查询根治。',
        '<strong>HTTP 会话与 CSRF</strong>：预测/窃取/固定会话 ID、CSRF 原理、Token + SameSite + Origin 防御。',
    ],
    'software': [
        '<strong>栈溢出</strong>：栈帧图（低→高：buffer → EBP → RET → 参数 → 环境变量）；32 位偏移 = EBP−buf+4；64 位 +8。',
        '<strong>Shellcode</strong>：execve 系统调用、去 <code>\\x00</code>、位置无关、坏字符与 NOP 雪橇。',
        '<strong>环境变量/Set-UID</strong>：动态链接器、外部程序/PATH、外部库、应用代码四类攻击面；secure_getenv。',
        '<strong>ret2libc</strong>：NX → 复用 libc；32 位 padding+system+exit+binsh；ASLR 用泄露/计算；Canary/ASLR/RELRO/checksec。',
    ],
    'fake': [
        '<strong>TCP</strong>：三次握手、SEQ/ACK；SYN flood、RST、会话劫持；关键在“半开队列/正确序号”。',
        '<strong>IP 欺骗</strong>：伪造源地址，盲攻击要猜 ISN；入口过滤/uRPF + ISN 随机化 + 加密。',
        '<strong>DNS</strong>：层次结构与递归/迭代查询；本地缓存中毒（能嗅探）vs 远程 Kaminsky（盲猜 txid/端口）；DNSSEC 防伪。',
    ],
    'ch1': [
        '<strong>四类攻击</strong>：物理（Local，实际接触）、主动（Server-side）、被动（Client-side）、中间人。',
        '<strong>分类 6 标准</strong>：互斥、完备、非二义、可重复、可接受、实用。',
        '<strong>五阶段</strong>：信息收集 → 权限获取 → 安装后门 → 扩大影响 → 清除痕迹；另记新版五步法。',
        '<strong>模型</strong>：Attack Lifecycle（8 阶段）、Cyber Kill Chain（7 阶段）、MITRE ATT&CK（战术/技术）。',
    ],
    'ch2': [
        '<strong>OSINT</strong>：公开来源、Google Hacking、Shodan、Whois、DNS/子域名、社交与历史记录。',
        '<strong>扫描</strong>：主机（在不在）、端口（开没开）、系统类型（是什么）；SYN/FIN/NULL/Xmas/ACK 原理。',
        '<strong>漏洞扫描</strong>：目的、组成、主动/被动、直接测试/推断/带凭证；<strong>拓扑探测</strong>：Traceroute、SNMP、设备识别、IP 定位。',
    ],
    'ch3': [
        '<strong>强度攻击</strong>：字典、暴力、组合、撞库、彩虹表。',
        '<strong>存储攻击</strong>：Linux /etc/shadow、Windows SAM/NTLM；保护文件、加盐、慢哈希。',
        '<strong>传输攻击</strong>：嗅探、键盘记录、钓鱼、重放；加密协议 + Nonce/时间戳 + MFA。',
    ],
    'ch6': [
        '<strong>九种提权</strong>：内核、Sudo、SUID、PATH、Cron、关键文件、Docker 组、NFS、MySQL UDF。',
        '<strong>后渗透</strong>：凭证挖掘（SSH 私钥/history/配置）、持久化（Cron/authorized_keys/Motd/WebShell）、清痕。',
        '<strong>防御</strong>：最小权限、补丁、sudoers/SUID/Cron 审计、日志/EDR/SIEM。',
    ],
    'drills': [
        '读代码：先找 source/sink 或关键字段，再算偏移/构造 payload。',
        '高频计算：32/64 位栈偏移、ret2libc 布局、Scapy 的 seq/ack、DNS 的 txid/端口。',
    ],
    'mock': [
        '严格按 20 选择 + 8 简答 + 4 综合（120 分钟）自测。',
        '简答先写定义与步骤，综合题按“定性—原理—利用—防御”分段；看评分点补缺。',
    ],
    'cheatsheet': [
        '考前最后 1 小时只看这页：公式、payload、字段、对比表、易错点。',
        '考场上先拿稳选择/简答，综合题把“根本修复 + 纵深防御 + 检测”写全。',
    ],
}

overview_html = render_md(read_doc('00_复习总纲与备考计划.md'))
plan_html = render_md(read_plan_doc('00_90分能力模型与总纲.md'))
schedule_html = route_schedule_day_links(render_md(read_schedule_overall()))
report_bank_html = render_md(read_plan_doc('02_实验报告原题库.md'))
# Give every Q heading a stable anchor (Q1–Q83) for the daily schedule links.
report_bank_html = re.sub(
    r'<h3>(Q(\d+))',
    r'<h3 id="q\2">\1',
    report_bank_html,
)
gap_fill_html = render_md(read_plan_doc('03_盲区补强_ret2libc与环境变量.md'))
checklist_html = render_md(read_plan_doc('04_全考点自测清单.md'))
review_html = render_md(read_plan_doc('05_复盘与考试执行.md'))
report_index_html = render_md(read_plan_doc('06_实验报告索引.md'))
web_html = render_md(read_doc('01_第4章_Web应用攻击.md'))
software_html = render_md(read_doc('02_第5章_软件漏洞.md'))
fake_html = render_md(read_doc('03_第7章_假消息攻击.md'))
drills_html = render_md(read_doc('05_计算与代码阅读专项.md'))
mock_html = render_md(read_doc('06_模拟卷与解析.md'))
cheatsheet_html = render_md(read_doc('07_考前一张纸.md'))

# 04 splits into four chapter sections; keep its preamble and the final one-line memory.
raw04 = read_doc('04_第1-2-3-6章速记.md')
first_ch = re.search(r'^## 第 1 章', raw04, flags=re.M)
assert first_ch, '04: cannot find 第1章 heading'
preamble04 = render_md(raw04[:first_ch.start()].strip())
rest04 = raw04[first_ch.start():]
chunks04 = re.split(r'(?=^## 第 \d+ 章 )', rest04, flags=re.M)
ch_bodies = {}
for chunk in chunks04:
    m = re.match(r'^## 第 (\d+) 章[^\n]*\n', chunk)
    if not m:
        continue
    num = int(m.group(1))
    ch_bodies[num] = render_md(chunk[m.end():])
assert set(ch_bodies) == {1, 2, 3, 6}, f'04 split unexpected: {sorted(ch_bodies)}'
ch_bodies[1] = preamble04 + ch_bodies[1]

sections = []

sections.append(section_html(
    'overview', '总 · 考前总览', '考情、优先级与复习计划',
    '先看分值、优先级和计划，再决定今天怎么学；下面是完整总纲。',
    overview_html, detail_label=None,
))

sections.append(section_html(
    'plan', '冲 · 90+ 总纲', '90+ 能力模型与备考总纲',
    '分数预算 · 四层能力 · 六种学习法 · 12 个实验报告覆盖矩阵 · 20 天总路线',
    plan_html, summary=SUMMARIES['plan'], detail_label=None,
))

sections.append(section_html(
    'schedule', '冲 · 20 天日程', '12.17 → 1.5 二十天冲刺总日程',
    '只保留整体 20 天日程表。点日期进入对应的每日学习计划，在计划页顶部可任意切换日期；12.22–12.26 为轻量日',
    schedule_html, summary=SUMMARIES['schedule'], detail_label=None,
))

sections.append(section_html(
    'report-bank', '冲 · 原题题库', '实验报告原题库（83 题）',
    '按 lab 编号：报告原题 · 报告观察 · 原题变式；先口述再看答案',
    report_bank_html, summary=SUMMARIES['report-bank'], detail_label=None,
))

sections.append(section_html(
    'gap-fill', '冲 · 盲区补强', 'ret2libc、ASLR/DEP/Canary 与环境变量攻击',
    '补上实验报告没有覆盖的两个大重点：栈不可执行时的代码复用 + Set-UID 环境变量四类向量',
    gap_fill_html, summary=SUMMARIES['gap-fill'], detail_label=None,
))

sections.append(section_html(
    'checklist', '冲 · 全考点自测', '全考点自测清单',
    '7 章逐条脱稿自测；核心第 4/5/7 章全勾，其余至少 80%',
    checklist_html, summary=SUMMARIES['checklist'], detail_label=None,
))

sections.append(section_html(
    'review', '冲 · 复盘与执行', '复盘系统与考试执行手册',
    '错题本 · 检查点复盘 · 模拟卷复盘 SOP · 20 天打卡 · 考试当天流程',
    review_html, summary=SUMMARIES['review'], detail_label=None,
))

sections.append(section_html(
    'report-index', '冲 · 报告索引', '实验报告索引与使用指南',
    'markitdown 转换对照 · 每份报告怎么读 · 报告覆盖缺口',
    report_index_html, summary=SUMMARIES['report-index'], detail_label=None,
))

sections.append(section_html(
    'web', '分 · 核心 01', '第 4 章 Web 应用攻击',
    'XSS · SQL 注入 · HTTP 会话与 CSRF',
    web_html, summary=SUMMARIES['web'], ppt_ids=['p05', 'p06', 'p07'], old_keys=OLD['ch4'],
))

sections.append(section_html(
    'software', '分 · 核心 02', '第 5 章 软件漏洞',
    '栈溢出 · Shellcode · 环境变量/Set-UID · ret2libc · 防护',
    software_html, summary=SUMMARIES['software'], ppt_ids=['p08', 'p09', 'p10'], old_keys=OLD['ch5'],
))

sections.append(section_html(
    'fake', '分 · 核心 03', '第 7 章 假消息攻击',
    '嗅探/ARP · TCP 攻击 · IP 欺骗 · DNS 欺骗与 DNSSEC',
    fake_html, summary=SUMMARIES['fake'], ppt_ids=['p13', 'p14'], old_keys=OLD['ch7'],
))

sections.append(section_html(
    'ch1', '分 · 非核心章节', '第 1 章 网络攻击技术',
    '分类标准、四类攻击、五阶段与攻击模型；物理攻击与社会工程学',
    ch_bodies[1], summary=SUMMARIES['ch1'], ppt_ids=['p01'], old_keys=OLD['ch1'],
))

sections.append(section_html(
    'ch2', '分 · 非核心章节', '第 2 章 信息收集技术',
    'OSINT · 主机/端口/系统扫描 · 漏洞扫描 · 拓扑探测',
    ch_bodies[2], summary=SUMMARIES['ch2'], ppt_ids=['p02', 'p03'], old_keys=OLD['ch2'],
))

sections.append(section_html(
    'ch3', '分 · 非核心章节', '第 3 章 口令攻击',
    '口令强度/存储/传输三类攻击及防范',
    ch_bodies[3], summary=SUMMARIES['ch3'], ppt_ids=['p04'], old_keys=OLD['ch3'],
))

sections.append(section_html(
    'ch6', '分 · 非核心章节', '第 6 章 操作系统渗透与提权',
    '九种提权路径 · 后渗透 · 防御',
    ch_bodies[6], summary=SUMMARIES['ch6'], ppt_ids=['p11', 'p12'], old_keys=[],
))

sections.append(section_html(
    'drills', '分 · 专项训练', '计算与代码阅读专项',
    '读代码 + 算偏移 + 构造 payload + 实验代码回忆',
    drills_html, summary=SUMMARIES['drills'],
))

sections.append(section_html(
    'mock', '分 · 模拟自测', '模拟卷与解析',
    '20 选择 + 8 简答 + 4 综合，按评分点检查',
    mock_html, summary=SUMMARIES['mock'],
))

sections.append(section_html(
    'cheatsheet', '分 · 考前速记', '考前一张纸',
    '公式、payload、字段、对比表与易错点',
    cheatsheet_html, summary=SUMMARIES['cheatsheet'],
))

# All PPT index
rows = []
for p in sorted(PPTS, key=lambda x: x['id']):
    pdf_url, pptx_url = ppt_urls(p)
    title_badges = ''
    if p.get('core'):
        title_badges = '<span class="badge badge-core">核心</span>'
    elif p['id'] == 'p07':
        title_badges = '<span class="badge badge-soft">扩展</span>'
    key_count = len(p.get('keys') or [])
    rows.append(
        '<tr>'
        f'<td class="nowrap">{esc(p.get("chapter", ""))}</td>'
        f'<td><strong>{esc(p["title"])}</strong>{title_badges}'
        f'<div class="ppt-file">{esc(p["file"])}.pptx</div></td>'
        f'<td class="nowrap">{PAGE_COUNTS[p["id"]]} 页</td>'
        f'<td class="nowrap">{key_count} 个</td>'
        f'<td class="nowrap"><a class="btn" href="{pdf_url}" target="_blank" rel="noopener">PDF</a> '
        f'<a class="btn" href="{pptx_url}" target="_blank" rel="noopener">PPTX</a></td>'
        '</tr>'
    )
ppt_index_html = (
    '<div class="table-wrap"><table class="ppt-index-table">'
    '<thead><tr><th>章节</th><th>课件</th><th>页数</th><th>关键页</th><th>链接</th></tr></thead>'
    f'<tbody>{"".join(rows)}</tbody></table></div>'
    '<p class="ppt-none">旧版 PDF 讲义已分别放在上半部分各章节的课件区，作为补充对照。</p>'
)
sections.append(section_html(
    'ppt-index', '课件 · 总表', '全部课件',
    '当前学习通课程中的 15 个 PPT：按章节排列，可直接打开完整 PDF 或 PPTX。',
    ppt_index_html, detail_label=None,
))

# ---------- shell ----------
key_total = sum(len(p.get('keys') or []) for p in PPTS)
nav = []
nav.append('<a href="index.html">← 今日学习</a>')
nav.append('<a href="moim.html">moim 新资料</a>')
nav.append('<a href="source-reading.html">源码关键行</a>')
nav.append('<a href="https://github.com/syc13901-cyber/network-attack-and-defense" target="_blank" rel="noopener">实验源代码 ↗</a>')
nav.append('<div class="nav-group-label">总</div>')
nav.append('<a href="#overview">考情与复习计划</a>')
nav.append('<div class="nav-group-label">冲刺 90+</div>')
nav.append('<a href="#plan">90+ 能力模型与总纲</a>')
nav.append('<a href="#schedule">12.17–1.5 二十天日程</a>')
nav.append('<a href="#report-bank">实验报告原题库</a>')
nav.append('<a href="#gap-fill">ret2libc / 环境变量补强</a>')
nav.append('<a href="#checklist">全考点自测清单</a>')
nav.append('<a href="#review">复盘与考试执行</a>')
nav.append('<a href="#report-index">实验报告索引</a>')
nav.append('<div class="nav-group-label">分</div>')
nav.append('<a href="#web">第4章 Web 应用攻击</a>')
nav.append('<a href="#software">第5章 软件漏洞</a>')
nav.append('<a href="#fake">第7章 假消息攻击</a>')
nav.append('<div class="nav-group-label">其它章节</div>')
nav.append('<a class="nav-sub" href="#ch1">第1章 网络攻击技术</a>')
nav.append('<a class="nav-sub" href="#ch2">第2章 信息收集技术</a>')
nav.append('<a class="nav-sub" href="#ch3">第3章 口令攻击</a>')
nav.append('<a class="nav-sub" href="#ch6">第6章 操作系统渗透与提权</a>')
nav.append('<div class="nav-group-label">专项</div>')
nav.append('<a href="#drills">计算与代码阅读专项</a>')
nav.append('<a href="#mock">模拟卷与解析</a>')
nav.append('<a href="#cheatsheet">考前一张纸</a>')
nav.append('<div class="nav-group-label">课件</div>')
nav.append('<a href="#ppt-index">全部课件</a>')
nav_html = '\n'.join(nav)

html_doc = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <meta name="description" content="网络攻防技术期末复习：章节讲义、课程 PPT 链接与关键页、代码专项、模拟卷。">
  <title>网络攻防技术 · 完整资料库</title>
  <link rel="stylesheet" href="assets/style.css">
  <link rel="stylesheet" href="assets/daily-widget.css">
  <link rel="stylesheet" href="assets/study-tools.css">
</head>
<body>
  <div class="layout">
    <aside class="sidebar" aria-label="复习导航">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">攻</span>
        <div>
          <div class="brand-title">网络攻防技术</div>
          <div class="brand-sub">期末复习 · 90+ 冲刺版</div>
        </div>
      </div>
      <nav class="nav" aria-label="章节导航">
{nav_html}
      </nav>
      <div class="sidebar-foot">
        <span>8 份讲义 · 15 个 PPT · {key_total} 张关键页 · 83 道报告原题</span>
        <span>点缩略图看关键页，按钮打开完整课件</span>
        <a href="#top">↑ 回到顶部</a>
      </div>
    </aside>

    <main class="main" id="top">
      <header class="hero">
        <div class="eyebrow">NETWORK ATTACK &amp; DEFENSE · FINAL REVIEW</div>
        <h1>网络攻防技术<span>期末复习</span></h1>
        <p class="hero-lead">按老师给出的复习重点，把 8 份讲义、课程 PPT 与关键页放在同一个地方。90+ 冲刺模块：12.17–1.5 二十天日程、83 道实验报告原题、ret2libc 盲区补强、全考点自测清单。</p>
        <div class="stats" aria-label="考试结构">
          <div class="stat"><strong>20 × 1</strong><span>单项选择题</span></div>
          <div class="stat"><strong>8 × 5</strong><span>问答题</span></div>
          <div class="stat"><strong>4 × 10</strong><span>综合分析题</span></div>
          <div class="stat"><strong>120 分钟</strong><span>考试时间</span></div>
        </div>
        <div class="hero-note">核心章节：<strong>第 4 章 Web 应用攻击</strong> · <strong>第 5 章 软件漏洞</strong> · <strong>第 7 章 假消息攻击</strong>；另有 1 道非标综合题。总评 = 期末 40% + 平时 60%。</div>
        <div class="hero-tip">左侧「冲刺 90+」直接进入备考系统；每章顶部是「本章课件」和关键页。点击缩略图可放大，按钮可打开完整 PDF 或 PPTX；讲义按「总览 → 课件 → 详细」排列。</div>
      </header>

{''.join(sections)}

      <footer class="page-footer">
        <strong>资料说明</strong>：根据课程 PPT、课程实验、老师复习重点整理。PPT 与旧版 PDF 来自学习通课程；关键页为课程 PPT 中选取的代表性页，完整内容请点开 PDF/PPTX。仅供个人复习使用。
      </footer>
    </main>
  </div>

  <div id="lightbox" class="lightbox" hidden role="dialog" aria-modal="true" aria-label="PPT 关键页预览">
    <div class="lightbox-card">
      <div class="lightbox-stage">
        <button class="lightbox-nav prev" type="button" aria-label="上一页">‹</button>
        <img id="lightbox-img" class="lightbox-img" alt="">
        <button class="lightbox-nav next" type="button" aria-label="下一页">›</button>
        <button class="lightbox-close" id="lightbox-close" type="button" aria-label="关闭">×</button>
      </div>
      <div class="lightbox-meta">
        <div>
          <div id="lightbox-source" class="lightbox-source"></div>
          <div id="lightbox-caption" class="lightbox-caption"></div>
          <span id="lightbox-count" class="lightbox-count"></span>
        </div>
        <div class="lightbox-actions">
          <a id="lightbox-pdf" class="btn" target="_blank" rel="noopener">在完整 PDF 中打开本页</a>
          <button id="lightbox-close-2" class="btn" type="button">关闭</button>
        </div>
      </div>
    </div>
  </div>

  <script src="assets/site.js"></script>
  <script src="assets/vendor/marked.umd.js"></script>
  <script src="assets/vendor/purify.min.js"></script>
  <script src="data/schedule.js"></script>
  <script src="assets/daily-widget.js"></script>
  <script src="assets/study-tools.js"></script>
</body>
</html>
'''

html_doc = route_viewer_links(html_doc)
(SITE / 'library.html').write_text(html_doc, encoding='utf-8')
print('written', SITE / 'library.html', (SITE / 'library.html').stat().st_size, 'bytes')
print('sections', len(sections), 'key_slides', key_total)
