import zipfile, os, re
from lxml import etree
from PIL import Image, ImageDraw, ImageFont

SRC = r"D:\forcollege\wlgfjs\homework\lab11_doc_2023141420127.docx"
OUT = r"D:\forcollege\wlgfjs\lab11_work\imgs"
os.makedirs(OUT, exist_ok=True)

z = zipfile.ZipFile(SRC)
doc = etree.fromstring(z.read("word/document.xml"))
rels = etree.fromstring(z.read("word/_rels/document.xml.rels"))
rid2target = {}
for r in rels:
    rid2target[r.get("Id")] = r.get("Target")
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}

order = []
for p in doc.iter("{%s}p" % NS["w"]):
    for blip in p.iter("{%s}blip" % NS["a"]):
        rid = blip.get("{%s}embed" % NS["r"])
        tgt = rid2target.get(rid)
        if tgt and "media" in tgt:
            order.append(tgt.replace("word/", ""))
print("total images in order:", len(order))
os.makedirs(OUT, exist_ok=True)
files = []
for i, tgt in enumerate(order):
    data = z.read("word/" + tgt)
    ext = os.path.splitext(tgt)[1].lower()
    fp = os.path.join(OUT, f"{i:02d}{ext}")
    with open(fp, "wb") as f:
        f.write(data)
    im = Image.open(fp)
    files.append((i, fp, im.size))
    print(i, tgt, im.size)

# contact sheets 3 cols x 3 rows
COLS, ROWS = 3, 3
CELL = 640
LABEL = 34
font = ImageFont.truetype("arial.ttf", 28) if os.path.exists("C:/Windows/Fonts/arial.ttf") else ImageFont.load_default()
per = COLS * ROWS
sheet_idx = 0
for start in range(0, len(files), per):
    batch = files[start:start+per]
    rows = (len(batch) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS*CELL, rows*(CELL//2+LABEL)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, fp, (w, h)) in enumerate(batch):
        r_, c_ = divmod(k, COLS)
        im = Image.open(fp).convert("RGB")
        im.thumbnail((CELL-10, CELL//2-10))
        x = c_*CELL + (CELL-im.width)//2
        y = r_*(CELL//2+LABEL) + LABEL
        sheet.paste(im, (x, y))
        d.text((c_*CELL+8, r_*(CELL//2+LABEL)+2), f"#{i}", fill="red", font=font)
    sp = os.path.join(OUT, f"sheet{sheet_idx}.jpg")
    sheet.save(sp, quality=72)
    print("sheet", sp, sheet.size)
    sheet_idx += 1
