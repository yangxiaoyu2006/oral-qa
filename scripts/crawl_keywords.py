# -*- coding: utf-8 -*-
"""按病种关键词定向补抓，补齐薄弱分区

用法：python scripts/crawl_keywords.py
每个关键词在站内搜索页取文章链接，逐篇抓正文；已在清单里的标题自动跳过。
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import sys
import time
import urllib.parse
from pathlib import Path

import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import extract_article, sanitize, write_docx, SKIP_WORDS
from app.organize_rules import classify

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
TODAY = dt.date.today().isoformat()

KEYWORDS = [
    "补牙", "充填治疗", "根管治疗", "牙髓炎", "根尖周炎", "根管治疗后",
    "洗牙", "牙周炎", "牙周治疗", "牙龈出血", "牙结石", "牙周手术",
    "拔牙", "智齿", "阻生智齿", "拔牙后", "干槽症",
    "种植牙", "镶牙", "假牙清洁", "烤瓷牙", "全瓷冠",
    "牙齿矫正", "牙套", "隐形矫正", "地包天",
    "窝沟封闭", "涂氟", "儿童刷牙", "乳牙",
    "牙外伤", "牙齿折断", "牙脱落",
    "牙齿敏感", "口臭", "口腔溃疡", "口腔癌", "黏膜",
    "孕前口腔检查", "孕期牙龈", "老年口腔", "义齿",
    "牙线", "电动牙刷", "漱口水", "含氟牙膏",
]


def norm(title: str) -> str:
    return re.sub(r"[\s“”‘’\"'\\|｜【】\[\]（）()？！!?，,。.、:：—\-]", "", title).lower()[:14]


def existing_titles() -> set[str]:
    if not MANIFEST.exists():
        return set()
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    return {norm(r[1]) for r in rows}


def search_links(kw: str, pages: int = 2) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for p in range(1, pages + 1):
        url = "https://www.cndent.com/"
        if p > 1:
            url = f"https://www.cndent.com/page/{p}/"
        url += "?s=" + urllib.parse.quote(kw)
        html = trafilatura.fetch_url(url)
        if not html:
            continue
        pairs = re.findall(
            r'<h[23][^>]*class="[^"]*entry-title[^"]*"[^>]*>\s*<a[^>]+href="(https?://www\.cndent\.com/archives/\d+)"[^>]*>(.*?)</a>',
            html, flags=re.S)
        for u, raw in pairs:
            t = re.sub(r"<[^>]+>", "", raw).replace("&#8211;", "-").replace("&amp;", "&").strip()
            if t and not any(w in t for w in SKIP_WORDS):
                out.append((u.replace("http://", "https://"), t))
        time.sleep(0.7)
    return list(dict.fromkeys(out))


def main() -> None:
    seen = existing_titles()
    added, idx = 0, 301
    rows = []
    for kw in KEYWORDS:
        links = search_links(kw)
        print(f"[{kw}] 搜到 {len(links)} 篇")
        for url, title in links:
            if norm(title) in seen:
                continue
            body, ok = "", False
            for attempt in range(2):
                html = trafilatura.fetch_url(url)
                if html:
                    body = extract_article(html)
                    if len(body) >= 300:
                        ok = True
                        break
                time.sleep(1.0)
            if not ok:
                continue
            topic, stage = classify(title, body)
            fname = f"M{idx:03d}_{sanitize(title)}.docx"
            path = OUT_DIR / fname
            if path.exists():
                idx += 1
                continue
            chars = write_docx(path, title, url, body)
            rows.append([fname, title, url, topic, topic, stage, "B", chars, TODAY])
            seen.add(norm(title))
            added += 1
            idx += 1
            print(f"    + {title[:36]} → {chars} 字 [{topic}]")
            time.sleep(0.7)

    if rows:
        old = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))
        body_old = old[1:]
        names = {r[0] for r in rows}
        merged = [r for r in body_old if r[0] not in names] + rows
        with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(old[0])
            w.writerows(merged)
    print(f"\n本次新增 {added} 篇")


if __name__ == "__main__":
    main()

