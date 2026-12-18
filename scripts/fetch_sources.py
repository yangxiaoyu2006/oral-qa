# -*- coding: utf-8 -*-
"""构建本地语料：能直连的网页直接抓正文，反爬站点改用 raw_txt 下的手工正文

用法：D:\\Anaconda\\envs\\rag_dental\\python.exe scripts\\fetch_sources.py
"""
import csv
import datetime as dt
import re
from pathlib import Path

import trafilatura
from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
RAW_DIR = ROOT / "knowledge" / "raw_txt"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
TODAY = dt.date.today().isoformat()

# name / title / url / zone / topic / stage / level / local_txt
SOURCES = [
    {"name": "01_健康口腔行动方案2019-2025", "title": "健康口腔行动方案（2019—2025年）",
     "url": "https://www.nhc.gov.cn/wjw/c100175/201902/c002b9b26914442880e1da477ad00c97.shtml",
     "zone": "预防保健", "topic": "政策与目标", "stage": "术前评估", "level": "A",
     "local": "01_健康口腔行动方案2019-2025.txt"},
    {"name": "02_口腔健康核心信息和知识要点", "title": "口腔健康核心信息和知识要点",
     "url": "http://www.nhc.gov.cn/jkj/c100063/201209/8dc8f1c4d4d74d4e8660bd49245fced4.shtml",
     "zone": "预防保健", "topic": "基础保健", "stage": "术前评估", "level": "A",
     "local": "02_口腔健康核心信息和知识要点.txt"},
    {"name": "03_WHO口腔卫生实况报道", "title": "口腔卫生（实况报道）",
     "url": "https://www.who.int/zh/news-room/fact-sheets/detail/oral-health",
     "zone": "预防保健", "topic": "疾病负担", "stage": "术前评估", "level": "A"},
    {"name": "04_WHO糖与龋齿", "title": "糖与龋齿（实况报道）",
     "url": "https://www.who.int/zh/news-room/fact-sheets/detail/sugars-and-dental-caries",
     "zone": "预防保健", "topic": "饮食与控糖", "stage": "术前评估", "level": "A"},
    {"name": "06_牙膏国家标准GBT8372-2017", "title": "牙膏 GB/T 8372—2017 标准信息",
     "url": "https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=75C994CB8D81BA2297AB899C62D0ED43",
     "zone": "预防保健", "topic": "口腔护理产品", "stage": "术前评估", "level": "A"},
    {"name": "09_中华口腔医学会科普资源站", "title": "中华口腔医学会口腔科普资源站",
     "url": "https://www.cndent.com/booksoforal",
     "zone": "诊疗修复", "topic": "科普条目索引", "stage": "术后维护", "level": "B"},
    {"name": "10_中华口腔医学会科普园地", "title": "中华口腔医学会科普园地",
     "url": "https://www.cndent.com/kepu",
     "zone": "诊疗修复", "topic": "科普条目索引", "stage": "术后维护", "level": "B"},
]


def clean(text: str) -> str:
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def write_docx(path: Path, title: str, url: str, body: str) -> int:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(10.5)

    doc.add_heading(title, level=1)
    meta = doc.add_paragraph(
        f"来源：{url}\n采集日期：{TODAY}\n用途：口腔健康科普问答系统知识库语料（仅内部教学使用）")
    meta.runs[0].font.size = Pt(9)

    chars = 0
    for block in body.split("\n"):
        block = block.strip()
        if not block:
            continue
        doc.add_paragraph(block)
        chars += len(block)
    doc.save(str(path))
    return chars


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for src in SOURCES:
        out = OUT_DIR / f"{src['name']}.docx"
        body = ""
        local = RAW_DIR / src["local"] if src.get("local") else None
        if local and local.exists():
            body = clean(local.read_text(encoding="utf-8"))
        else:
            html = trafilatura.fetch_url(src["url"])
            if html:
                body = clean(trafilatura.extract(html, include_comments=False,
                                                 include_tables=True) or "")
        if len(body) < 200:
            print(f"[保留原文件] {src['title']}：本次未取到正文")
            continue
        chars = write_docx(out, src["title"], src["url"], body)
        print(f"[OK] {out.name}  {chars} 字")

    # 按目录里实际存在的文件重建清单
    rows = []
    meta_by_name = {s["name"]: s for s in SOURCES}
    for docx in sorted(OUT_DIR.glob("*.docx")):
        s = meta_by_name.get(docx.stem)
        if not s:
            continue
        doc = Document(str(docx))
        chars = sum(len(p.text) for p in doc.paragraphs)
        rows.append([docx.name, s["title"], s["url"], s["zone"], s["topic"],
                     s["stage"], s["level"], chars, TODAY])

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "标题", "来源URL", "分区", "主题", "治疗阶段", "可信等级", "字数", "采集日期"])
        w.writerows(rows)

    total = sum(r[7] for r in rows)
    print(f"\n共 {len(rows)} 篇，合计 {total} 字\n清单：{MANIFEST}")


if __name__ == "__main__":
    main()
