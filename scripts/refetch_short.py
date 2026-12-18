# -*- coding: utf-8 -*-
"""短篇抢救：按来源 URL 重抓正文，抓不全且无实质内容的删除

用法：python scripts/refetch_short.py
"""
from __future__ import annotations

import csv
import re
import time
from pathlib import Path

import trafilatura
from docx import Document

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import extract_article, sanitize, write_docx

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"

META = re.compile(r"^(来源|采集日期|用途)[:：]")
NO_CONTENT = ("系列视频", "系列短视频", "专家解读", "科普资源站", "科普园地")


def body_and_url(path: Path) -> tuple[str, str]:
    doc = Document(str(path))
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    body = "\n".join(p for p in paras if not META.match(p))
    url = ""
    for p in paras:
        if p.startswith("来源"):
            url = p.split("：", 1)[-1].strip()
    return body, url


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    fixed, dropped = [], []
    for r in rows:
        path = OUT_DIR / r[0]
        body, url = body_and_url(path)
        n = len(re.sub(r"\s", "", body))
        if n >= 600 or r[0].startswith(("01", "02", "03", "04", "06", "W")):
            continue
        new = ""
        if url.startswith("http"):
            for _ in range(2):
                html = trafilatura.fetch_url(url)
                if html:
                    new = (extract_article(html) or "").strip()
                    if len(re.sub(r"\s", "", new)) >= 600:
                        break
                time.sleep(0.8)
        if len(re.sub(r"\s", "", new)) >= max(600, n * 1.4):
            write_docx(path, r[1], url, new)
            fixed.append((r[0], n, len(re.sub(r"\s", "", new))))
        else:
            path.unlink(missing_ok=True)
            dropped.append((r[0], n))

    print(f"重抓补齐 {len(fixed)} 篇；删除 {len(dropped)} 篇无正文/目录型")
    for f in fixed:
        print("  补", f[0][:40], f[1], "→", f[2])


if __name__ == "__main__":
    main()
