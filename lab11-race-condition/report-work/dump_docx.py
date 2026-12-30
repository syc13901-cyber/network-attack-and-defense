import docx
from docx.oxml.ns import qn

doc = docx.Document(r"D:\forcollege\wlgfjs\homework\lab11_doc_2023141420127.docx")
print("=== sections ===")
for s in doc.sections:
    print("page", s.page_width, s.page_height, "margins", s.left_margin, s.right_margin, s.top_margin, s.bottom_margin)

print("=== body children ===")
body = doc.element.body
pi = -1
for child in body.iterchildren():
    tag = child.tag.split('}')[1]
    if tag == 'p':
        pi += 1
        p = doc.paragraphs[pi]
        text = p.text.strip()
        # find drawings
        drawings = child.findall('.//' + qn('a:blip'))
        imgs = len(drawings)
        # image extents
        exts = []
        for ext in child.findall('.//' + qn('wp:extent')):
            exts.append((ext.get('cx'), ext.get('cy')))
        style = p.style.name if p.style is not None else '?'
        runs_info = []
        for r in p.runs:
            f = r.font
            runs_info.append((r.text[:12], f.name, f.size.pt if f.size else None, f.bold))
        print(f"p{pi} style={style!r} imgs={imgs} exts={exts} text={text[:80]!r}")
        if text:
            print("    runs:", runs_info[:3])
    elif tag == 'tbl':
        print("TABLE")
    else:
        print("other:", tag)
