# -*- coding: utf-8 -*-
"""抓取中华口腔医学会“口腔科普”栏目文章，转 Word 存进 knowledge/docx

用法：python scripts/crawl_cndent.py [最大文章数]
策略：先翻分类页收集文章链接，再逐篇抓正文；标题命中通知/会议类黑名单的跳过。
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
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
INDEX_CSV = ROOT / "data" / "crawl_index.csv"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
TODAY = dt.date.today().isoformat()

CATEGORY = "https://www.cndent.com/archives/category/" + urllib.parse.quote("口腔科普") + "/page/{}"

# 通知、会议、培训、赛事类页面，不是科普内容
SKIP_WORDS = ("通知", "培训班", "周报", "会议", "征集", "预登记", "巡讲", "研讨会",
              "邀请函", "招生", "招标", "采购", "招聘", "启动", "开幕", "收官",
              "成功举办", "召开", "学术会议", "报名", "竞赛", "预通知", "公告",
              "嘉年华", "走进", "参加", "义诊", "捐赠", "慰问", "表彰", "志愿者",
              "论坛", "大会", "座谈", "沙龙", "发布会", "签约")

# 主题归类：命中关键词即归入对应分区
TOPIC_RULES = [
    ("儿童口腔", ("儿童", "孩子", "宝宝", "乳牙", "窝沟", "氟", "婴幼", "青少年")),
    ("龋病与补牙", ("龋", "蛀牙", "补牙", "充填", "虫牙", "牙洞")),
    ("根管治疗", ("根管", "牙髓", "根尖", "杀神经")),
    ("牙周治疗", ("牙周", "牙龈", "洗牙", "洁治", "牙石", "牙结石", "出血", "刮治")),
    ("拔牙与智齿", ("拔牙", "智齿", "阻生", "干槽症")),
    ("修复与种植", ("种植", "义齿", "镶牙", "牙冠", "烤瓷", "全瓷", "嵌体", "假牙")),
    ("正畸与矫正", ("正畸", "矫正", "牙套", "矫治", "错颌", "牙齿不齐", "地包天")),
    ("牙外伤", ("外伤", "磕", "撞", "折断", "脱落")),
    ("孕产妇口腔", ("孕", "妊娠", "哺乳")),
    ("口腔黏膜与全身", ("黏膜", "口腔癌", "口臭", "溃疡", "扁平苔藓", "全身")),
    ("牙齿美白与美观", ("美白", "氟斑牙", "四环素", "贴面", "颜色", "美观", "笑容")),
]
STAGE_RULES = [
    ("术后维护", ("术后", "修复后", "维护", "清洁", "复查", "复诊")),
    ("术前评估", ("预防", "保健", "检查", "刷牙", "牙膏", "牙线", "饮食", "糖", "习惯")),
]


def sanitize(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\n\r\t]', "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name[:40]


def classify(title: str, body: str) -> tuple[str, str, str, str]:
    text = title + body[:400]
    topic = "口腔科普"
    for name, kws in TOPIC_RULES:
        if any(k in text for k in kws):
            topic = name
            break
    stage = "治疗"
    for name, kws in STAGE_RULES:
        if any(k in text for k in kws):
            stage = name
            break
    return topic, topic, stage, "B"


def strip_tags(html: str) -> str:
    html = re.sub(r"<script.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    html = re.sub(r"</p>", "\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html)
    html = html.replace("&nbsp;", " ").replace("&#8211;", "-").replace("&amp;", "&")
    return html


def extract_article(html: str) -> str:
    text = trafilatura.extract(html, include_comments=False, include_tables=True) or ""
    if len(text) < 300:
        m = re.search(r'<div[^>]+class="[^"]*entry-content[^"]*"[^>]*>(.*?)</div>\s*<div',
                      html, flags=re.S)
        if m:
            text = strip_tags(m.group(1))
    lines = [" ".join(l.split()) for l in text.splitlines()]
    return "\n".join(l for l in lines if l)


def write_docx(path: Path, title: str, url: str, body: str) -> int:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(10.5)
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")

    h = doc.add_heading(title, level=1)
    for run in h.runs:
        run.font.name = "宋体"
        run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")

    meta = doc.add_paragraph(f"来源：{url}\n采集日期：{TODAY}\n用途：口腔健康科普问答系统知识库语料（仅内部教学使用）")
    meta.runs[0].font.size = Pt(9)

    chars = 0
    for block in body.split("\n"):
        block = block.strip()
        if not block:
            continue
        p = doc.add_paragraph(block)
        for run in p.runs:
            run.font.name = "宋体"
            run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
        chars += len(block)
    doc.save(str(path))
    return chars


def harvest_links(max_pages: int = 40) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    empty_streak = 0
    for page in range(1, max_pages + 1):
        html = trafilatura.fetch_url(CATEGORY.format(page))
        if not html:
            print(f"  第 {page} 页抓取失败，跳过")
            empty_streak += 1
            if empty_streak >= 3:
                break
            time.sleep(1.5)
            continue
        pairs = re.findall(
            r'<h[23][^>]*class="[^"]*entry-title[^"]*"[^>]*>\s*<a[^>]+href="(https?://www\.cndent\.com/archives/\d+)"[^>]*>(.*?)</a>',
            html, flags=re.S)
        if not pairs:
            pairs2 = re.findall(r'href="(https?://www\.cndent\.com/archives/\d+)"[^>]*>([^<]{6,80})<', html)
            pairs = pairs2
        new = 0
        for url, raw in pairs:
            title = re.sub(r"<[^>]+>", "", raw)
            title = title.replace("&#8211;", "-").replace("&amp;", "&").strip()
            url = url.replace("http://", "https://")
            if url not in found and title and not any(w in title for w in SKIP_WORDS):
                found[url] = title
                new += 1
        print(f"  分类页 {page}：新增 {new} 篇，累计 {len(found)}")
        if new == 0:
            empty_streak += 1
            if empty_streak >= 2:
                break
        else:
            empty_streak = 0
        time.sleep(0.6)
    return sorted(found.items())


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("== 第一步：收集文章链接 ==")
    links = harvest_links()
    print(f"共收集到候选文章 {len(links)} 篇")

    INDEX_CSV.parent.mkdir(parents=True, exist_ok=True)
    with INDEX_CSV.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["标题", "URL"])
        w.writerows([[t, u] for u, t in links])

    existing = {p.name.split("_", 2)[-1][:20] for p in OUT_DIR.glob("K*.docx")}
    done = 0
    rows = []
    print("== 第二步：逐篇抓正文 ==")
    for url, title in links:
        if done >= limit:
            break
        if any(sanitize(title)[:20] in e for e in existing):
            continue
        body = ""
        for attempt in range(3):
            html = trafilatura.fetch_url(url)
            if html:
                body = extract_article(html)
                if len(body) >= 300:
                    break
            time.sleep(1.2 * (attempt + 1))
        if len(body) < 300:
            print(f"[跳过] {title}（正文不足 300 字）")
            time.sleep(0.8)
            continue

        topic, sub, stage, level = classify(title, body)
        fname = f"K{done + 101:03d}_{sanitize(title)}.docx"
        path = OUT_DIR / fname
        chars = write_docx(path, title, url, body)
        rows.append([fname, title, url, topic, sub, stage, level, chars, TODAY])
        done += 1
        print(f"[{done}/{min(limit, len(links))}] {title[:30]} → {chars} 字")
        time.sleep(0.9)

    # 合并清单：保留原有行，追加新行
    old = []
    if MANIFEST.exists():
        with MANIFEST.open("r", encoding="utf-8-sig") as fh:
            old = list(csv.reader(fh))[1:]
    names = {r[0] for r in rows}
    merged = [r for r in old if r[0] not in names] + rows
    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "标题", "来源URL", "分区", "主题", "治疗阶段", "可信等级", "字数", "采集日期"])
        w.writerows(merged)

    total = sum(int(r[7]) for r in merged)
    print(f"\n新增 {done} 篇；清单共 {len(merged)} 篇，{total} 字")


if __name__ == "__main__":
    main()
