# -*- coding: utf-8 -*-
"""把语料 docx 的中文字体统一设为宋体，修掉方框加叉（缺字形）"""
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

TARGETS = [
    Path("D:/毕业设计/knowledge/docx"),
    Path(r"C:\Users\ZhuanZ.DESKTOP-PH97BKO\Desktop\毕业设计\参考资料\语料"),
]
FONT = "宋体"


def set_run_font(run) -> None:
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.insert(0, fonts)
    fonts.set(qn("w:eastAsia"), FONT)
    fonts.set(qn("w:ascii"), FONT)
    fonts.set(qn("w:hAnsi"), FONT)


def fix(path: Path) -> int:
    doc = Document(str(path))
    changed = 0
    for style in doc.styles:
        try:
            rpr = style.element.get_or_add_rPr()
        except AttributeError:
            continue
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = rpr.makeelement(qn("w:rFonts"), {})
            rpr.insert(0, fonts)
        if fonts.get(qn("w:eastAsia")) != FONT:
            fonts.set(qn("w:eastAsia"), FONT)
            changed += 1
        if style.name in ("Normal", "Title", "Heading 1"):
            fonts.set(qn("w:ascii"), FONT)
            fonts.set(qn("w:hAnsi"), FONT)
    for para in doc.paragraphs:
        for run in para.runs:
            set_run_font(run)
            changed += 1
    doc.save(str(path))
    return changed


def main() -> None:
    for folder in TARGETS:
        if not folder.exists():
            print(f"[无此目录] {folder}")
            continue
        for docx in sorted(folder.glob("*.docx")):
            if docx.name.startswith("~$"):
                continue  # Word 打开时产生的临时锁文件
            n = fix(docx)
            print(f"[已修] {docx.name}：{n} 处字体")

    # 回读确认
    for folder in TARGETS:
        if folder.exists():
            sample = next(iter(sorted(folder.glob("*.docx")), None))
            if sample:
                xml = Document(str(sample)).paragraphs[0].runs[0]._element.xml
                print(f"校验 {sample.name}: {'eastAsia=宋体' if '宋体' in xml else '未生效'}")


if __name__ == "__main__":
    main()
