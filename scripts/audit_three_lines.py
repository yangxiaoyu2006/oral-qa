# -*- coding: utf-8 -*-
"""三线覆盖体检：病前保护 / 病中救治 / 病后护理 × 主题矩阵

用法：python scripts/audit_three_lines.py
输出：docs/三线覆盖矩阵.md
"""
from __future__ import annotations

import collections
import csv
import re
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
REPORT = ROOT / "docs" / "三线覆盖矩阵.md"

PRE = ("预防", "刷牙", "牙线", "牙缝刷", "含氟", "涂氟", "窝沟封闭", "控糖", "减糖",
        "饮食", "定期检查", "口腔检查", "洁牙", "洗牙", "漱口", "冲牙器", "戒烟",
        "口腔卫生习惯", "健康习惯", "自我保健", "孕前", "筛查", "早期发现")
CURE = ("龋", "充填", "补牙", "根管", "牙髓", "根尖", "牙周治疗", "刮治", "翻瓣",
         "拔牙", "智齿", "阻生", "种植", "修复", "牙冠", "嵌体", "正畸", "矫治",
         "外伤", "折断", "脱位", "脓肿", "止痛", "消炎", "手术", "治疗")
POST = ("术后", "拔牙后", "根管治疗后", "补牙后", "种植后", "种植术后", "修复后",
         "冠修复后", "矫正期间", "正畸期间", "戴牙套", "保持器", "洁牙后", "洗牙后",
         "复查", "复诊", "定期维护", "维护期", "义齿清洁", "假牙清洁", "护理",
         "注意事项", "饮食注意", "并发症", "随访")

TOPICS = ["预防保健", "口腔护理用品", "龋病与补牙", "根管治疗", "牙周治疗",
          "拔牙与智齿", "修复与种植", "正畸与矫正", "牙外伤", "儿童口腔",
          "孕产妇口腔", "老年口腔", "口腔黏膜与全身", "通用口腔科普"]


def text_of(path: Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    hits = collections.Counter()
    docs_pre, docs_cure, docs_post = [], [], []
    per_topic = collections.defaultdict(lambda: collections.Counter())

    for r in rows:
        body = text_of(OUT_DIR / r[0])
        text = r[1] + "\n" + body
        n_pre = sum(text.count(k) for k in PRE)
        n_cure = sum(text.count(k) for k in CURE)
        n_post = sum(text.count(k) for k in POST)
        topic = r[4] if len(r) > 4 else r[3]
        per_topic[topic]["病前"] += n_pre
        per_topic[topic]["病中"] += n_cure
        per_topic[topic]["病后"] += n_post
        if n_pre >= 3:
            docs_pre.append(r[1])
        if n_cure >= 3:
            docs_cure.append(r[1])
        if n_post >= 2:
            docs_post.append(r[1])

    lines = ["# 三线覆盖矩阵", "",
             f"语料共 {len(rows)} 篇，按关键词命中统计（病前≥3 处、病中≥3 处、病后≥2 处即计入一篇）。", "",
             "## 一、总体", "",
             "| 主线 | 命中篇数 | 占比 |",
             "| --- | --- | --- |",
             f"| 病前保护 | {len(docs_pre)} | {len(docs_pre)/len(rows):.0%} |",
             f"| 病中救治 | {len(docs_cure)} | {len(docs_cure)/len(rows):.0%} |",
             f"| 病后护理 | {len(docs_post)} | {len(docs_post)/len(rows):.0%} |",
             "", "## 二、主题 × 三线（关键词出现次数）", "",
             "| 主题 | 病前 | 病中 | 病后 | 判读 |", "| --- | --- | --- | --- | --- |"]
    for t, c in sorted(per_topic.items(), key=lambda x: -(x[1]["病中"] + x[1]["病前"])):
        flag = []
        if c["病前"] < 20:
            flag.append("病前薄")
        if c["病中"] < 20:
            flag.append("病中薄")
        if c["病后"] < 10:
            flag.append("病后薄")
        lines.append(f"| {t} | {c['病前']} | {c['病中']} | {c['病后']} | {'；'.join(flag) or '均衡'} |")

    lines += ["", "## 三、结论", ""]
    weak = [(t, c) for t, c in per_topic.items() if c["病后"] < 10]
    if weak:
        lines.append("病后护理偏薄的主题：" + "、".join(t for t, _ in weak))
    else:
        lines.append("三线均有覆盖。")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:8]))
    print("报告：", REPORT)


if __name__ == "__main__":
    main()
