# -*- coding: utf-8 -*-
"""按学校《毕业论文（设计）撰写规范》生成论文 docx（框架 + 组装）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import thesis_text as TX
import thesis_text2 as TX2
import thesis_text3 as TX3

OUT = Path(r"C:\Users\ZhuanZ.DESKTOP-PH97BKO\Desktop\毕业设计\2401302073-杨小雨-毕业论文.docx")
SONG, HEI, TNR = "宋体", "黑体", "Times New Roman"
BODY_SIZE = 12


def set_run_font(run, cn=SONG, size=BODY_SIZE, bold=False, en=TNR):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)


def style_font(style, cn=SONG, size=BODY_SIZE, bold=False):
    style.font.name = TNR
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cn)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]


doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.6)

normal = doc.styles["Normal"]
style_font(normal, cn=SONG, size=BODY_SIZE)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)

for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
    st = doc.styles[name]
    style_font(st, cn=HEI, size=size)
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)


def para(text="", indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=BODY_SIZE,
         cn=SONG, bold=False, space_before=0, space_after=0, line=1.5, first_line=24):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    pf.first_line_indent = Pt(first_line) if indent else Pt(0)
    if text:
        r = p.add_run(text)
        set_run_font(r, cn=cn, size=size, bold=bold)
    return p


def h1(text, page_break=True):
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.page_break_before = page_break
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_font(r, cn=HEI, size=16)
    return p


def h2(text):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_font(r, cn=HEI, size=14)
    return p


def h3(text):
    p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_font(r, cn=HEI, size=12)
    return p


def caption(text, before=True):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6 if before else 3)
    pf.space_after = Pt(4 if before else 8)
    pf.line_spacing = 1.0
    r = p.add_run(text)
    set_run_font(r, cn=SONG, size=10.5)
    return p


def formula(text, num):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.tab_stops.add_tab_stop(Cm(7.0), 1)
    pf.tab_stops.add_tab_stop(Cm(15.4), 2)
    r0 = p.add_run("\t")
    set_run_font(r0, size=12)
    r = p.add_run(text)
    set_run_font(r, size=12)
    r2 = p.add_run("\t（%s）" % num)
    set_run_font(r2, size=12)
    return p


def set_cell(cell, text, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, cn=SONG):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.0
    r = p.add_run(text)
    set_run_font(r, cn=cn, size=size)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def three_line_table(rows, widths, left_cols=()):
    widths = [w if hasattr(w, "twips") else Cm(w) for w in widths]
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = 1
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    total = sum(int(w.twips) for w in widths)
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(total))
    for j, w in enumerate(widths):
        t.columns[j].width = w
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            set_cell(t.cell(i, j), str(val), align=align, cn=HEI if i == 0 else SONG)
            t.cell(i, j).width = widths[j]
    for i, row in enumerate(t.rows):
        for cell in row.cells:
            tcpr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for edge in ("top", "left", "bottom", "right"):
                el = OxmlElement("w:%s" % edge)
                if edge == "top":
                    el.set(qn("w:val"), "single")
                    el.set(qn("w:sz"), "12" if i == 0 else "0")
                elif edge == "bottom":
                    el.set(qn("w:val"), "single")
                    el.set(qn("w:sz"), "12" if i == len(t.rows) - 1 else ("6" if i == 0 else "0"))
                else:
                    el.set(qn("w:val"), "none")
                    el.set(qn("w:sz"), "0")
                el.set(qn("w:space"), "0")
                el.set(qn("w:color"), "000000")
                borders.append(el)
            tcpr.append(borders)
    trpr = t.rows[0]._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:tblHeader"))
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    return t


def add_picture(path, width_cm):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(8)
    pf.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    return p


def field_page_number(paragraph):
    r = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    r._r.append(f1); r._r.append(it); r._r.append(f2)
    set_run_font(r, size=10.5)


def add_toc_field():
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.line_spacing = 1.5
    r = p.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = ' TOC \\o "1-3" \\h \\z \\u '
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "（目录：在 Word 中右键“更新域”即可生成）"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    r._r.append(b); r._r.append(it); r._r.append(s); r._r.append(t); r._r.append(e)
    set_run_font(r, size=12)


def code_block(lines, size=10.5):
    for line in lines:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(24)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.15
        r = p.add_run(line)
        set_run_font(r, cn=SONG, size=size, en="Consolas")


def nb(text):
    """把“图 3-1”“表 6-2”里的连字符换成不换行连字符，避免行末被拆成两行"""
    import re
    return re.sub(r"(图|表) (\d)-(\d)", lambda m: m.group(1) + " " + m.group(2) + "\u2011" + m.group(3),
                  text)


def render(blocks):
    for b in blocks:
        kind = b[0]
        if kind == "h1":
            h1(b[1], page_break=b[2] if len(b) > 2 else True)
        elif kind == "h2":
            h2(b[1])
        elif kind == "h3":
            h3(b[1])
        elif kind == "p":
            para(nb(b[1]))
        elif kind == "cap":
            caption(nb(b[1]))
        elif kind == "fig":
            add_picture(b[1], b[3] if len(b) > 3 else 14.5)
            caption(b[2], before=False)
        elif kind == "tbl":
            caption(b[1])
            three_line_table(b[2], b[3], b[4] if len(b) > 4 else ())
            sp = doc.add_paragraph()
            sp.paragraph_format.first_line_indent = Pt(0)
            sp.paragraph_format.space_after = Pt(0)
            sp.paragraph_format.line_spacing = 1.0
            sp.add_run("").font.size = Pt(6)
        elif kind == "eq":
            formula(b[1], b[2])
        elif kind == "code":
            code_block(b[1], b[2] if len(b) > 2 else 10.5)
        elif kind == "refs":
            for i, ref in enumerate(TX3.REFERENCES, start=1):
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.first_line_indent = Pt(0)
                pf.left_indent = Pt(0)
                pf.space_after = Pt(4)
                pf.line_spacing = 1.5
                pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                r = p.add_run("[%d]  %s" % (i, ref))
                set_run_font(r, size=10.5)


# ================= 封面 =================
for _ in range(2):
    para("", indent=False)
para("武汉职业技术大学", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, cn=HEI, size=26, space_after=6)
para("毕业论文（设计）", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, cn=HEI, size=26, space_after=30)
for _ in range(2):
    para("", indent=False)
para("基于国产大模型的口腔科普", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, cn=HEI, size=20, space_after=4)
para("检索增强问答系统", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, cn=HEI, size=20, space_after=8)
para("——以本地官方科普知识库为依托", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, space_after=36)
for _ in range(2):
    para("", indent=False)
for k, v in (("学    院", "人工智能学院（信创产业学院）"), ("专    业", "人工智能技术应用"),
             ("班    级", "智能24302班"), ("学    号", "2401302073"),
             ("姓    名", "杨小雨"), ("指导教师", "李贤贞")):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Pt(0)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    r1 = p.add_run(k + "：")
    set_run_font(r1, cn=HEI, size=14)
    r2 = p.add_run(v + "　")
    set_run_font(r2, cn=SONG, size=14)
for _ in range(3):
    para("", indent=False)
para("2026 年 12 月", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=14)

# ================= 摘要 / Abstract / 目录 =================
h1("摘    要")
for t in TX.ABSTRACT_CN:
    para(t)
p = para("", indent=False, space_before=12)
r = p.add_run(TX.KEYWORDS_CN)
set_run_font(r, size=12)

h1("Abstract")
for t in TX.ABSTRACT_EN:
    para(t)
p = para("", indent=False, space_before=12)
r = p.add_run(TX.KEYWORDS_EN)
set_run_font(r, size=12)

p = doc.add_paragraph()
p.paragraph_format.page_break_before = True
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = Pt(0)
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(14)
r = p.add_run("目    录")
set_run_font(r, cn=HEI, size=16)
add_toc_field()

# ================= 正文新节（页码从 1 开始） =================
new_sec = doc.add_section(WD_SECTION.NEW_PAGE)
new_sec.top_margin, new_sec.bottom_margin = Cm(2.54), Cm(2.54)
new_sec.left_margin, new_sec.right_margin = Cm(3.0), Cm(2.6)
pgnum = OxmlElement("w:pgNumType")
pgnum.set(qn("w:start"), "1")
new_sec._sectPr.append(pgnum)
new_sec.footer.is_linked_to_previous = False
fp = new_sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field_page_number(fp)

render(TX.BODY_1)
render(TX2.BODY_2)
render(TX3.BODY_3)

doc.save(OUT)
print("saved", OUT)
