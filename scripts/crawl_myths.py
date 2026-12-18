# -*- coding: utf-8 -*-
"""定向补抓“常见误区与谣言”类科普（严格标题过滤，宁缺毋滥）

用法：python scripts/crawl_myths.py
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import extract_article, sanitize, write_docx
from scripts.crawl_keywords import search_links, existing_titles, norm

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"

KEYWORDS = ["真相", "辟谣", "误区", "是真的吗", "要不要", "能不能", "说法"]

BAD = ("学会", "科协", "专委会", "直播", "节目", "预告", "活动", "名单", "会议",
       "通知", "合作", "报道", "举办", "开展", "大赛", "倡议", "决议", "回信",
       "年度报告", "系列", "短视频", "电子书", "表彰", "荣获", "入选", "入选名单")
GOOD = ("真相", "辟谣", "误区", "谣言", "误解", "吗", "？", "?", "能不能", "要不要", "说法",
        "听说", "其实", "别再", "误区")


def main() -> None:
    seen = existing_titles()
    added, idx = 0, 701
    for kw in KEYWORDS:
        links = search_links(kw, pages=2)
        print(f"[{kw}] 搜到 {len(links)} 篇")
        for url, title in links:
            if norm(title) in seen:
                continue
            if any(b in title for b in BAD) or not any(g in title for g in GOOD):
                continue
            body, ok = "", False
            for _ in range(2):
                html = trafilatura.fetch_url(url)
                if html:
                    body = extract_article(html)
                    if len(body) >= 300:
                        ok = True
                        break
                time.sleep(1.0)
            if not ok:
                continue
            path = OUT_DIR / f"M{idx:03d}_{sanitize(title)}.docx"
            if path.exists():
                idx += 1
                continue
            chars = write_docx(path, title, url, body)
            seen.add(norm(title))
            added += 1
            idx += 1
            print(f"    + {title[:42]} → {chars} 字")
            time.sleep(0.7)
    print(f"\n本次新增 {added} 篇")


if __name__ == "__main__":
    main()
