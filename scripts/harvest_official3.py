# -*- coding: utf-8 -*-
"""批量抓取医院/卫健委官网科普正文（第三批：补检索盲区）"""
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
    ("龋洞充填后出现咀嚼疼是什么原因", "https://dentist.org.cn/Html/News/Articles/12549.html"),
    ("小洞磨完为什么会成大洞", "https://www.dentist.org.cn/Html/News/Articles/12574.html"),
    ("吃东西经常塞牙是怎么回事", "https://dentist.org.cn/Html/News/Articles/13024.html"),
    ("老年人为什么易发生根面龋", "https://dentist.org.cn/Html/News/Articles/12761.html"),
    ("什么是老年人急性龋猖獗性龋", "https://www.dentist.org.cn/Html/News/Articles/12837.html"),
    ("老年人继发龋是怎么回事", "https://www.dentist.org.cn/Html/News/Articles/12839.html"),
    ("最有效护齿方式是清洁", "https://dentist.org.cn/Html/News/Articles/15366.html"),
    ("中国居民口腔健康指南", "https://www.dentist.org.cn/Html/News/Articles/12044.html"),
    ("全瓷贴面美学修复", "https://www.dentist.org.cn/Html/Mobile/Articles/13948.html"),
    ("缺牙不可怕种植牙了解一下", "https://www.hxkq.org/Html/News/Articles/9582.html"),
    ("种牙还有门槛有这些身体情况要注意", "https://www.hxkq.org/Html/News/Articles/14075.html"),
    ("种植牙该如何维护", "https://www.hxkq.org/Html/News/Articles/9486.html"),
    ("牙体牙髓疾病如何处理", "https://hxkq.org/Html/News/Articles/9479.html"),
    ("疫情时期口腔护理怎么做", "https://hxkq.org/Html/News/Articles/9285.html"),
    ("牙齿杀了神经还能用吗", "https://hxkq.org/Html/News/Articles/11252.html"),
    ("牙齿一定要洁白吗", "https://wsjkw.sh.gov.cn/jthl/20230323/54245f74d4744a7e959f50f940c8b1c1.html"),
    ("保牙与拔牙的那些事", "https://wszx.wsjkw.sh.gov.cn/wjw-front/interview/review?id=006663"),
    ("别盲目炫白科学亮牙不踩雷", "http://www.ccskqyy.com/info/7074"),
    ("牙齿美白大揭秘科学美白不踩坑",
     "https://www.btch.edu.cn/ksdh/kqk/jkjy_kqk/87349fdc8c8742dab6812d07ce8b83d1.htm"),
]


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=701):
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
