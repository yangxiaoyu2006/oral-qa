# -*- coding: utf-8 -*-
"""批量抓取医院/卫健委官网科普正文（第二批）

用法：python scripts/harvest_official2.py
输出：knowledge/docx/O6xx_*.docx，正文 <400 字丢弃
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.crawl_cndent import sanitize, write_docx
from scripts.fetch_official import pdf_text

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"

SOURCES = [
    ("爱你的牙其实很容易", "https://www.hxkq.org/Html/News/Articles/11662.html"),
    ("牙龈长脓包喝凉茶有用吗", "https://www.hxkq.org/Html/News/Articles/18315.html"),
    ("龋病背后的隐形杀手", "https://hxkq.org/Html/News/Articles/18153.html"),
    ("准妈妈你的口腔保健做好了吗", "https://www.hxkq.org/Html/News/Articles/5678.html"),
    ("不吃糖就不会长虫牙吗", "https://hxkq.org/Html/News/Articles/10663.html"),
    ("如何从小养成正确刷牙习惯", "https://www.hxkq.org/Html/News/Articles/11245.html"),
    ("洗牙会让牙齿松动牙缝变大吗", "https://hxkq.org/Html/News/Articles/14059.html"),
    ("笑起来不够美可能你还需要正牙", "https://www.hxkq.org/Html/News/Articles/9001.html"),
    ("如何正确预防及应对口腔急诊问题", "https://hxkq.org/Html/News/Articles/9487.html"),
    ("智齿又发炎了怎么办", "https://hxkq.org/Html/News/Articles/14068.html"),
    ("缺牙不补危害大种植牙了解下", "https://hxkq.org/Html/News/Articles/11664.html"),
    ("黄根管做实牙根保留自己牙", "https://www.hxkq.org/Html/News/Articles/4204.html"),
    ("我这牙是不是拔了就能种", "https://www.dentist.org.cn/Html/News/Articles/46661.html"),
    ("拔智齿之后这样做好得快", "https://www.dentist.org.cn/Html/News/Articles/41196.html"),
    ("口腔常见病有哪些如何就诊", "https://dentist.org.cn/Html/News/Articles/12530.html"),
    ("拔牙后到底该不该吃点消炎药", "https://dentist.org.cn/Html/News/Articles/17984.html"),
    ("成年后再想正畸到底晚不晚", "https://www.dentist.org.cn/Html/News/Articles/44023.html"),
    ("牙周病拖不得洁牙护龈是关键", "https://www.dentist.org.cn/Html/News/Articles/16451.html"),
    ("洗牙后仍问题重重可能是它作祟", "https://www.dentist.org.cn/Html/News/Articles/16340.html"),
    ("牙膏无法替代医生专业治疗", "https://www.dentist.org.cn/Html/News/Articles/43318.html"),
    ("嘴里老有味儿先查查牙周炎", "https://www.dentist.org.cn/Html/News/Articles/39563.html"),
    ("塞牙非小事千万别忽视", "https://dentist.org.cn/Html/News/Articles/43844.html"),
    ("如何预防儿童龋病", "https://ss.bjmu.edu.cn/Html/News/Articles/1188.html"),
    ("呵护口腔健康从正确饮食开始", "https://ss.bjmu.edu.cn/Html/News/Articles/6538.html"),
    ("四步轻松防龋齿", "https://ss.bjmu.edu.cn/Html/News/Articles/103163.html"),
    ("龋齿是怎样形成的", "https://ss.bjmu.edu.cn/Html/News/Articles/101151.html"),
    ("牙齿矫正与面部美学", "https://ss.bjmu.edu.cn/Html/News/Articles/109.html"),
    ("守护全生命周期口腔健康", "https://wsjkw.sh.gov.cn/gzdt1/20260920/e8afbb81d3b0440c84fe896bc5d547af.html"),
    ("缺牙不补危害竟然这么大", "https://wsjkw.sh.gov.cn/jthl/20240911/f66e5340986045519e7423fa9adebfe0.html"),
    ("牙齿缺失如何防治", "https://wsjkw.sh.gov.cn/jthl/20230925/105e602cad5045b6aaf70c1e2fcaae16.html"),
    ("怎样结束牙疼被伤害的牙神经有话说", "https://wsjkw.sh.gov.cn/jthl/20211022/8f4393f689e6477e9b61878703ba2a88.html"),
    ("牙齿说明书", "https://wsjkw.sh.gov.cn/jthl/20240219/defedc48e9dc4f1bbc41cb2be8e1dfaf.html"),
    ("选择牙膏有讲究", "https://wsjkw.sh.gov.cn/jthl/20261026/5c6e3014dd3b4233942d62fc470e087b.html"),
    ("儿童换牙期应该注意些啥", "https://wsjkw.sh.gov.cn/etbj/20260630/4de0f9e1ce9f4b8a83c4f3ec6b993d4d.html"),
    ("儿童牙膏怎么选", "https://wsjkw.sh.gov.cn/etbj/20260831/b0299e295e8f485ab9e92080ba55d27e.html"),
    ("儿童口腔保健怎么做", "https://wsjkw.sh.gov.cn/etbj/20200722/8ebe013f8e594dcc8b9202105ab42681.html"),
    ("孩子换牙期家长应该知道的三件事", "https://wsjkw.sh.gov.cn/etbj/20240923/c1e7619d1aed452c82c0ef748232089d.html"),
    ("全生命周期口腔保健核心信息",
     "https://www.nhc.gov.cn/ylyjs/gzdt/202409/fb0739ef18ae42329bac79154355fdf8/files/1733882287580_93496.pdf"),
    ("儿童口腔健康在线访谈",
     "http://www.nhc.gov.cn/wjw/zxft/hdjl_zxft_detail.shtml?id=42f71153dc7e4a93ac86baa6f12fd6d4"),
]


def main() -> None:
    added = 0
    for i, (title, url) in enumerate(SOURCES, start=601):
        path = OUT_DIR / f"O{i:03d}_{sanitize(title)}.docx"
        if path.exists():
            print(f"[跳过] {title}")
            continue
        try:
            if url.lower().split("?")[0].endswith(".pdf"):
                body = pdf_text(url)
            else:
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
