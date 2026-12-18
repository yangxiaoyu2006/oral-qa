# -*- coding: utf-8 -*-
"""批量抓取第六批：拍片辐射、补牙材料脱落、看牙费用与医保"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import sanitize, write_docx

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"

SOURCES = [
    ("拍牙片会影响身体吗", "https://www.zdyfy.cn/jkkp/kpwz/content_36453"),
    ("看牙拍片有辐射真相一次说清", "https://www.bjhrh.cn/Html/News/Articles/2822.html"),
    ("补牙材料脱落怎么办", "https://www.youlai.cn/yyk/article/577902.html"),
    ("充填修复体脱落或崩裂怎么处理", "https://dentist.org.cn/Html/News/Articles/12042.html"),
    ("单颗种植牙费用由哪几部分构成", "https://www.nhsa.gov.cn/art/2024/1/12/art_109_11954.html"),
    ("医保如何助力实现看牙自由", "https://ybj.km.gov.cn/c/2025-03-27/4964749.shtml"),
]


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=1001):
        path = OUT_DIR / f"O{i:03d}_{sanitize(title)}.docx"
        if path.exists():
            print(f"[跳过] {title}")
            continue
        try:
            html = trafilatura.fetch_url(url)
            body = trafilatura.extract(html, include_comments=False, favor_recall=True) if html else ""
        except Exception as exc:  # noqa: BLE001
            print(f"[失败] {title}: {exc}")
            continue
        body = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", (body or "").strip())
        n = len(re.sub(r"\s", "", body))
        if n < 400:
            print(f"[丢弃] {title}: {n} 字")
            continue
        chars = write_docx(path, title, url, body)
        added += 1
        print(f"[OK] {title} → {chars} 字")
        time.sleep(0.5)
    print(f"\n新增 {added} 篇")


if __name__ == "__main__":
    main()
