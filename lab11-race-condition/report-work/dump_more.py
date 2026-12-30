import docx
from lxml import etree
doc = docx.Document(r"D:\forcollege\wlgfjs\homework\lab11_doc_2023141420127.docx")
print("=== docDefaults ===")
styles = doc.styles.element
dd = styles.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}docDefaults')
print(etree.tostring(dd, pretty_print=True).decode()[:1500])
p21 = doc.paragraphs[21]
print("p21 align:", p21.paragraph_format.alignment, "first_line:", p21.paragraph_format.first_line_indent, "line:", p21.paragraph_format.line_spacing)
print("p21 runs:", len(p21.runs))
for i, r in enumerate(p21.runs[:6]):
    has = bool(r._r.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip'))
    print(i, 'draw' if has else 'txt', repr(r.text[:30]))
