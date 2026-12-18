# -*- coding: utf-8 -*-
"""抓取官方/三甲口腔机构科普原文，补齐内容缺口

用法：python scripts/fetch_official.py
命名：O001_标题.docx（O 系列＝官方机构科普）
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import fitz
import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import sanitize, write_docx

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"

SOURCES = [
    ("拔牙之后的故事，了解一下", "https://www.hxkq.org/Html/News/Articles/8996.html"),
    ("牙齿被撞飞了，还有救吗", "https://www.shsmu.edu.cn/kqxy/info/1023/3651.htm"),
    ("怀孕牙疼别硬扛", "http://ws.sanya.gov.cn/wjwsite/jkjy/202608/d0a9d6230fca45afb4a325cc0d200476.shtml"),
    ("孕期牙疼能不能拔牙", "https://www.hxkq.org/Html/News/Articles/18230.html"),
    ("种完牙并非终点，长期守护刚刚开始", "https://sxwjw.shaanxi.gov.cn/ywgz/gbbj/202512/t20251229_3600277.html"),
    ("准妈妈口腔健康不容忽视", "https://wsjkw.sh.gov.cn/ycfbj/20230706/7b4bb70a6af14505970baccd834b2fbe.html"),
    ("什么是根管治疗", "https://ss.bjmu.edu.cn/Html/News/Articles/1179.html"),
    ("显微根管治疗：牙齿里的微观救援队", "https://www.hxkq.org/Html/News/Articles/18176.html"),
    ("为啥洗完牙医生还让我做刮治", "https://wjw.beijing.gov.cn/bmfw_20143/jkzs/jksh/202601/t20260126_4466970.html"),
    ("补牙材料那么多到底该选哪一种", "https://www.beijing.gov.cn/fuwu/bmfw/sy/jrts/202609/t20260908_4855148.html"),
    ("儿童地包天的矫治时机", "http://wjw.binzhou.gov.cn/art/2023/1/30/art_317307_10297166.html"),
    ("警惕沉默杀手，早筛早防阻断口腔癌", "https://sxws.sx.gov.cn/col/col1511107/art/2026/art_dd74fdae8d114fd48654187aa8de826c.html"),
    ("2026年全国爱牙日重点人群口腔健康核心信息",
     "https://www.nhc.gov.cn/ylyjs/gzdt/202609/a5d831441714460fb70d96791abd0553/files/3.2026年全国爱牙日重点人群口腔健康核心信息.pdf"),
    ("月子里不刷牙牙齿全松了", "https://wjw.sz.gov.cn/wzx/content/post_11111888.html"),
    ("孕产期口腔全程护航", "http://www.china.com.cn/zhibo/content_118744580.shtml"),
    ("牙齿漂白治疗技术操作指南",
     "https://www.cndent.com/wp-content/uploads/2021/06/牙齿漂白治疗技术操作指南.pdf"),
    ("正畸治疗的前言后语", "https://www.dentist.org.cn/Html/News/Articles/46646.html"),
    ("种植牙全流程揭秘", "https://www.zryhyy.com.cn/zryh/c104659/202602/265da9fa9cef4811bb8ef926e44dfcba.shtml"),
    ("种植牙与全口义齿修复", "https://wjw.beijing.gov.cn/bmfw_20143/jkzs/jksh/202512/t20251211_4336551.html"),
    ("牙周翻瓣术操作规范",
     "https://www.cndent.com/wp-content/uploads/2026/06/6.-团体标准的征求意见稿-26年CSA团标结项-牙周翻瓣术操作规范.pdf"),
    ("牙外伤为何要定期复查", "https://www.dentist.org.cn/Html/News/Articles/12750.html"),
    ("牙外伤急救与运动防护", "https://bxszxyy.com/Html/News/Articles/14257.html"),
    ("口腔治疗后的注意事项", "https://fjdent.com/Article/30815"),
    ("窝沟封闭与牙齿涂氟", "http://wsjkw.rizhao.gov.cn/art/2023/10/31/art_265851_10306706.html"),
]


def pdf_text(path_or_url: str) -> str:
    import urllib.parse
    import urllib.request
    safe = urllib.parse.quote(path_or_url, safe=":/?=&%")
    data = urllib.request.urlopen(safe, timeout=30).read()
    doc = fitz.open(stream=data, filetype="pdf")
    return "\n".join(page.get_text() for page in doc)


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=1):
        path = OUT_DIR / f"O{i:03d}_{sanitize(title)}.docx"
        if path.exists():
            print(f"[跳过] {title}")
            continue
        try:
            if url.lower().endswith(".pdf"):
                body = pdf_text(url)
            else:
                html = trafilatura.fetch_url(url)
                body = trafilatura.extract(html, include_comments=False, favor_recall=True) if html else ""
        except Exception as exc:  # noqa: BLE001
            print(f"[失败] {title}: {exc}")
            continue
        body = (body or "").strip()
        body = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", body)
        if len(body) < 400:
            print(f"[失败] {title}: 正文过短 {len(body)}")
            continue
        chars = write_docx(path, title, url, body)
        added += 1
        print(f"[OK] {title} → {chars} 字")
        time.sleep(0.6)
    print(f"\n新增 {added} 篇")


if __name__ == "__main__":
    main()

