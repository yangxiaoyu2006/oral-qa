# -*- coding: utf-8 -*-
"""批量抓取医院/卫健委官网科普正文（第四批：术后护理与黏膜病）"""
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
    ("拔牙后这些事项需注意", "https://wsjkw.sh.gov.cn/jthl/20201112/4112d8c96a1e451ca48690f34353ca61.html"),
    ("冠修复根管治疗后牙齿的保护伞",
     "https://wsjkw.sh.gov.cn/jthl/20250918/b446b59700d44281b988db7b8656ef56.html"),
    ("牙齿拔出后应该注意些什么", "https://dentist.org.cn/Html/News/Articles/13170.html"),
    ("种植牙治疗后应该注意什么", "https://www.dentist.org.cn/Html/News/Articles/13231.html"),
    ("我又长溃疡了得不得是癌", "https://hxkq.org/Html/News/Articles/9013.html"),
    ("口腔扁平苔藓是啥会传染不", "https://www.hxkq.org/Html/News/Articles/18090.html"),
    ("复发性口腔溃疡那些折磨人的小麻烦", "https://www.hxkq.org/Html/News/Articles/18149.html"),
    ("家门口的社区标准化口腔诊室", "https://wsjkw.sh.gov.cn/gzdt1/20241212/94a93585bc304ad9ade664f721832e33.html"),
]


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=801):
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
