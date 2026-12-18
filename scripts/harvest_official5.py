# -*- coding: utf-8 -*-
"""批量抓取医院/卫健委官网科普正文（第五批：老年/全身/误区/就诊）"""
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
    ("老了未必掉牙", "https://wsjkw.sh.gov.cn/lnbj/20210716/09f82f1b66da4a1787d56634d39af64f.html"),
    ("糖尿病牙周病轮番来袭控糖护牙是关键",
     "https://wsjkw.sh.gov.cn/tnb/20240521/03eed66ee2ce4fa78410709b321273d8.html"),
    ("老年人防治根面龋享受高质量晚年", "https://wsjkw.sh.gov.cn/lnbj/20230925/c22929e42bf241858ed30862a8fd379d.html"),
    ("幸福的底气藏在一口健康好牙里", "http://www.ccskqyy.com/info/6575"),
    ("定期口腔检查会发现这些潜在问题", "http://www.ccskqyy.com/info/6192"),
    ("刷牙后要不要漱口", "http://www.ccskqyy.com/info/6169"),
    ("智齿九宗罪建议尽早拔除", "http://www.ccskqyy.com/info/2530"),
    ("老年人口腔健康保健秘籍", "http://www.ccskqyy.com/kqyy/185/1181.html"),
    ("国家卫健委新闻发布会儿童口腔健康文字实录",
     "https://www.nhc.gov.cn/xcs/c100122/202508/8458a47948274283ab01c6cc672d8015.shtml"),
    ("牙周科能治哪些病", "https://www.whuss.com/article/8256"),
    ("武大口腔范湖院区就诊信息", "https://www.whuss.com/article/10118"),
    ("武大口腔二七院区就诊信息", "https://www.whuss.com/article/8271"),
]


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=901):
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
