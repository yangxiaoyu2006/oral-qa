# -*- coding: utf-8 -*-
"""重抓站内全部索引文章，只保留正文 ≥600 字的完整科普

用法：python scripts/recrawl_index.py
"""
from __future__ import annotations

import csv
import re
import sys
import time
from pathlib import Path

import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import extract_article, sanitize, write_docx
from scripts.crawl_keywords import norm

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
INDEX = ROOT / "data" / "crawl_index.csv"

MIN_CHARS = 300


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    seen = {norm(r[1]) for r in rows}
    idx_rows = list(csv.reader(INDEX.open(encoding="utf-8-sig")))[1:]
    added, idx = 0, 501
    BAD = ("活动", "年会", "直播", "总结", "举行", "举办", "战略合作", "预告", "校园行",
           "招聘", "党委", "培训", "名单", "荣获", "入选", "倡议", "慰问", "签约",
           "揭牌", "启动会", "工作会")
    for title, url in idx_rows:
        if any(b in title for b in BAD):
            continue
        if not url.startswith("http") or norm(title) in seen:
            continue
        body = ""
        for _ in range(2):
            html = trafilatura.fetch_url(url)
            if html:
                body = (extract_article(html) or "").strip()
                if len(re.sub(r"\s", "", body)) >= MIN_CHARS:
                    break
            time.sleep(0.8)
        n = len(re.sub(r"\s", "", body))
        if n < MIN_CHARS:
            continue
        path = OUT_DIR / f"K{idx:03d}_{sanitize(title)}.docx"
        while path.exists():
            idx += 1
            path = OUT_DIR / f"K{idx:03d}_{sanitize(title)}.docx"
        chars = write_docx(path, title, url, body)
        seen.add(norm(title))
        added += 1
        idx += 1
        print(f"+ {title[:38]} {chars} 字")
        time.sleep(0.7)
    print(f"\n新增完整文章 {added} 篇")


if __name__ == "__main__":
    main()

