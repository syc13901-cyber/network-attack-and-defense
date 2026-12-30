import docx
from docx.shared import Pt
doc = docx.Document(r"D:\forcollege\wlgfjs\homework\lab11_doc_2023141420127.docx")

for name in ["Normal", "Heading 1", "Heading 3"]:
    st = doc.styles[name]
    f = st.font
    print(name, "| font:", f.name, "| eastasia:", st.element.rPr.rFonts.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia') if st.element.rPr is not None and st.element.rPr.rFonts is not None else None, "| size:", f.size.pt if f.size else None, "| bold:", f.bold, "| color:", f.color.rgb if f.color and f.color.rgb else None)
    pf = st.paragraph_format
    print("   spacing: before", pf.space_before, "after", pf.space_after, "line", pf.line_spacing, "| indent first:", pf.first_line_indent, "left:", pf.left_indent, "| align:", pf.alignment)

print("=== p23 xml ===")
p = doc.paragraphs[23]
print(p._p.xml[:2000])
print("=== p17 (heading 作业题目) xml ===")
print(doc.paragraphs[17]._p.xml[:1200])
print("=== p22 (心得体会) runs ===")
for r in doc.paragraphs[22].runs:
    print(repr(r.text), r.font.size, r.font.bold)
