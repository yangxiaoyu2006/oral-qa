# -*- coding: utf-8 -*-
"""按“病前保护 / 病中救治 / 病后护理”三线定向补抓薄弱环节

用法：python scripts/crawl_three_lines.py
仅保留科普正文：标题非新闻类，正文 ≥400 字且确属本篇主题。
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

KEYWORDS = [
    "拔牙后注意事项", "拔牙后护理", "干槽症 预防", "智齿 拔除 术后",
    "根管治疗后", "根管治疗后 牙冠", "补牙后注意事项", "补牙后 敏感",
    "种植牙术后护理", "种植牙 术后", "种植前评估", "种植牙 术前检查",
    "洗牙后注意事项", "牙周治疗 维护", "牙周 复查",
    "正畸期间 口腔卫生", "戴牙套 清洁", "正畸 保持器", "正畸前 检查",
    "窝沟封闭 后", "涂氟 后", "儿童 术后 护理",
    "义齿 清洁", "假牙 护理", "牙齿美白 后 护理",
    "牙外伤 后", "牙齿 摔断 处理",
    "孕期 口腔护理", "产后 口腔",
    "术前 口腔检查", "口腔 治疗 前 准备",
]

BAD = ("学会", "科协", "专委会", "直播", "节目", "预告", "活动", "名单", "会议",
       "通知", "合作", "报道", "举办", "开展", "大赛", "倡议", "决议", "回信",
       "年度报告", "系列", "短视频", "电子书", "表彰", "荣获", "入选", "招聘",
       "西部行", "公益", "党建", "抗疫", "表彰", "援疆", "援藏")
GOOD_TITLE = ("后", "术后", "护理", "维护", "复查", "复诊", "注意", "清洁",
              "术前", "评估", "准备", "敏感", "保持器", "预防", "保养")
GOOD_BODY = ("术后", "复查", "复诊", "护理", "维护", "注意", "清洁", "出血",
             "饮食", "肿", "疼", "抗生素", "漱口")


def main() -> None:
    seen = existing_titles()
    added, idx = 0, 301
    for kw in KEYWORDS:
        links = search_links(kw, pages=2)
        print(f"[{kw}] 搜到 {len(links)} 篇")
        for url, title in links:
            if norm(title) in seen:
                continue
            if any(b in title for b in BAD) or not any(g in title for g in GOOD_TITLE):
                continue
            body, ok = "", False
            for _ in range(2):
                html = trafilatura.fetch_url(url)
                if html:
                    body = extract_article(html)
                    if 400 <= len(body) <= 8000 and body.count("牙") >= 5:
                        ok = True
                        break
                time.sleep(1.0)
            if not ok:
                continue
            if sum(1 for k in GOOD_BODY if k in body) < 3:
                continue
            path = OUT_DIR / f"K{idx:03d}_{sanitize(title)}.docx"
            if path.exists():
                idx += 1
                continue
            chars = write_docx(path, title, url, body)
            seen.add(norm(title))
            added += 1
            idx += 1
            print(f"    + {title[:40]} → {chars} 字")
            time.sleep(0.8)
    print(f"\n本次新增 {added} 篇")


if __name__ == "__main__":
    main()
