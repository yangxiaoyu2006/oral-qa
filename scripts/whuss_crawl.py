# -*- coding: utf-8 -*-
"""抓取武汉大学口腔医院官网：就诊指南类文章 + 17 个院区信息

输出：knowledge/docx 下就诊类语料；data/organizations.csv 机构信息子库
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import time
from pathlib import Path

import trafilatura

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import extract_article, sanitize, write_docx

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
ORG_CSV = ROOT / "data" / "organizations.csv"
TODAY = dt.date.today().isoformat()

HOSPITAL = "武汉大学口腔医院"
ARTICLE_CATS = {"40": "服务流程", "41": "就诊须知", "52": "专家门诊时刻表",
                "95": "停诊公告", "81": "惠民服务"}

CAMPUSES = [
    ("武胜路院区", 22), ("武胜路凯德院区", 60), ("二七院区", 23), ("前进四路院区", 24),
    ("唐家墩院区", 25), ("菱角湖万达院区", 110), ("赵家条院区", 26), ("沌口院区", 27),
    ("归元寺北路院区", 28), ("青山院区", 29), ("中商广场院区", 30), ("古田院区", 31),
    ("宜昌门诊部", 32), ("金银潭院区", 34), ("汉街凯德院区", 35), ("和平大道院区", 36),
    ("范湖院区", 101),
]


def clean_body(html: str) -> str:
    t = trafilatura.extract(html, include_comments=False, include_tables=True) or ""
    body = t.split("分享到：")[-1] if "分享到：" in t else t
    body = body.split("027-87686110")[0]
    lines = [" ".join(l.split()) for l in body.splitlines()]
    return "\n".join(l for l in lines if l)


def append_manifest(rows: list[list]) -> None:
    if not rows:
        return
    data = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))
    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(data[0])
        w.writerows(data[1:] + rows)


def harvest_articles() -> list[list]:
    rows, idx = [], 501
    seen_urls: set[str] = set()
    for cat, label in ARTICLE_CATS.items():
        html = trafilatura.fetch_url(f"https://www.whuss.com/category/{cat}")
        if not html:
            continue
        links = re.findall(r'href="(https://www\.whuss\.com/article/(\d+))"', html)
        urls = list(dict.fromkeys(u for u, _ in links))
        for u in urls:
            if u in seen_urls:
                continue
            seen_urls.add(u)
            h2 = trafilatura.fetch_url(u)
            if not h2:
                continue
            title = re.sub(r"<[^>]+>", "", (re.findall(r"<title>(.*?)</title>", h2) or [""])[0]).strip()
            title = title.replace(" - 武汉大学口腔医院", "").strip()
            body = clean_body(h2)
            if len(body) < 200:
                continue
            fname = f"W{idx:03d}_武大口腔_{sanitize(label)}_{sanitize(title)}.docx"
            path = OUT_DIR / fname
            if path.exists():
                idx += 1
                continue
            chars = write_docx(path, f"{HOSPITAL}｜{label}｜{title}", u, body)
            rows.append([fname, f"{label}：{title}", u, "就诊指引", f"{label}", "术前评估", "A", chars, TODAY])
            idx += 1
            print(f"    + [{label}] {title[:30]} → {chars} 字")
            time.sleep(0.7)
    return rows


def parse_campus(text: str) -> dict:
    addr = re.search(r"地址：([^\n]{4,60})", text)
    tel = re.search(r"(?:咨询电话|电话)：([^\n]{6,40})", text)
    hour = re.search(r"门诊时间：([^\n]{2,120})", text)
    return {
        "地址": addr.group(1).strip() if addr else "",
        "电话": tel.group(1).strip() if tel else "",
        "门诊时间": hour.group(1).strip() if hour else "",
    }


def harvest_campuses() -> tuple[list[list], list[list]]:
    doc_rows, org_rows = [], []
    idx = 521
    for name, cat in CAMPUSES:
        url = f"https://www.whuss.com/category/{cat}"
        html = trafilatura.fetch_url(url)
        if not html:
            print(f"[失败] {name}")
            continue
        body = clean_body(html)
        info = parse_campus(body)
        district = ""
        m = re.search(r"(洪山区|武昌区|江汉区|江岸区|硚口区|汉阳区|青山区|东西湖区|汉南区|蔡甸区|江夏区|黄陂区|新洲区|东湖新技术开发区|宜昌市)", info["地址"])
        if m:
            district = m.group(1)
        if len(body) < 60:
            continue
        fname = f"W{idx:03d}_武大口腔_{sanitize(name)}信息.docx"
        path = OUT_DIR / fname
        chars = write_docx(path, f"{HOSPITAL}{name}｜地址与门诊时间", url, body)
        doc_rows.append([fname, f"{HOSPITAL}{name}｜就诊信息", url, "就诊指引", "院区信息", "术前评估", "A", chars, TODAY])
        org_rows.append([f"{HOSPITAL}{name}", "武汉", district, "公立三级甲等口腔专科医院",
                         "口腔全科；龋病充填；根管治疗；牙周治疗；拔牙与阻生齿；修复与种植；正畸；儿童口腔；口腔颌面外科",
                         info["地址"], info["门诊时间"], "官网/官方微信公众号预约挂号",
                         "https://www.whuss.com", TODAY])
        print(f"    + {name}｜{info['地址'][:24]}")
        idx += 1
        time.sleep(0.6)
    return doc_rows, org_rows


def write_org_csv(rows: list[list]) -> None:
    header = ["机构名", "城市", "行政区", "机构类型", "诊疗项目", "地址", "门诊时间", "预约方式", "官网", "采集日期"]
    old = []
    if ORG_CSV.exists():
        old = list(csv.reader(ORG_CSV.open(encoding="utf-8-sig")))[1:]
    names = {r[0] for r in rows}
    merged = [r for r in old if r[0] not in names] + rows
    with ORG_CSV.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(merged)
    print(f"机构子库：{len(merged)} 条 → {ORG_CSV}")


def main() -> None:
    print("== 就诊指南类文章 ==")
    art_rows = harvest_articles()
    print("== 院区信息 ==")
    doc_rows, org_rows = harvest_campuses()
    append_manifest(art_rows + doc_rows)
    write_org_csv(org_rows)


if __name__ == "__main__":
    main()
