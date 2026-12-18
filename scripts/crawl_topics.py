# -*- coding: utf-8 -*-
"""抓取指定栏目（默认“专家科普视频”）的问答型科普文章

用法：python scripts/crawl_topics.py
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

CATEGORIES = ["口腔科普/专家科普视频"]
MAX_PAGES = 12


def norm(title: str) -> str:
    return re.sub(r"[\s“”‘’\"'\\|｜【】\[\]（）()？！!?，,。.、:：—\-]", "", title).lower()[:14]


def load_existing() -> set[str]:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    return {norm(r[1]) for r in rows}


def harvest(cat: str) -> list[tuple[str, str]]:
    base = "https://www.cndent.com/archives/category/" + urllib.parse.quote(cat) + "/page/{}"
    found: dict[str, str] = {}
    for page in range(1, MAX_PAGES + 1):
        html = trafilatura.fetch_url(base.format(page))
        if not html:
            break
        pairs = re.findall(
            r'<h[23][^>]*class="[^"]*entry-title[^"]*"[^>]*>\s*<a[^>]+href="(https?://www\.cndent\.com/archives/\d+)"[^>]*>(.*?)</a>',
            html, flags=re.S)
        new = 0
        for u, raw in pairs:
            t = re.sub(r"<[^>]+>", "", raw).replace("&#8211;", "-").replace("&amp;", "&").strip()
            if t and not any(w in t for w in SKIP_WORDS) and u not in found:
                found[u] = t
                new += 1
        print(f"  {cat} 第 {page} 页：{new} 篇，累计 {len(found)}")
        if new == 0:
            break
        time.sleep(0.6)
    return list(found.items())


def main() -> None:
    seen = load_existing()
    rows, idx, added = [], 401, 0
    for cat in CATEGORIES:
        print(f"== {cat} ==")
        for url, title in harvest(cat):
            if norm(title) in seen:
                continue
            body, ok = "", False
            for attempt in range(2):
                html = trafilatura.fetch_url(url)
                if html:
                    body = extract_article(html)
                    if len(body) >= 250:
                        ok = True
                        break
                time.sleep(1.0)
            if not ok:
                continue
            topic, stage = classify(title, body)
            fname = f"E{idx:03d}_{sanitize(title)}.docx"
            path = OUT_DIR / fname
            if path.exists():
                idx += 1
                continue
            chars = write_docx(path, title, url, body)
            rows.append([fname, title, url, topic, topic, stage, "B", chars, TODAY])
            seen.add(norm(title))
            idx += 1
            added += 1
            print(f"    + {title[:34]} → {chars} 字 [{topic}]")
            time.sleep(0.7)

    if rows:
        all_rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))
        merged = all_rows[1:] + rows
        with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(all_rows[0])
            w.writerows(merged)
    print(f"\n新增 {added} 篇")


if __name__ == "__main__":
    main()
