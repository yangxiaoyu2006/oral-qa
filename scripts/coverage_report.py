# -*- coding: utf-8 -*-
"""语料覆盖度体检：按需求维度统计命中的文章，找出缺口"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
OUT = ROOT / "docs" / "语料覆盖矩阵.md"

DIMENSIONS = [
    ("日常清洁与保护", ("刷牙", "牙线", "牙缝刷", "牙膏", "漱口", "冲牙器", "洗牙", "洁治")),
    ("饮食与控糖", ("糖", "碳酸饮料", "饮食", "零食", "甜食")),
    ("龋病与补牙", ("龋", "蛀牙", "补牙", "充填", "牙洞")),
    ("根管治疗与牙髓病", ("根管", "牙髓", "根尖", "杀神经")),
    ("牙周病治疗", ("牙周", "牙龈", "牙石", "刮治", "牙周炎")),
    ("拔牙与智齿", ("拔牙", "智齿", "阻生", "干槽")),
    ("修复与种植", ("种植", "义齿", "镶牙", "牙冠", "烤瓷", "全瓷", "假牙", "嵌体")),
    ("正畸与矫正", ("正畸", "矫正", "牙套", "矫治", "地包天", "错颌")),
    ("儿童口腔", ("儿童", "孩子", "宝宝", "乳牙", "窝沟", "涂氟", "婴幼儿")),
    ("孕产妇口腔", ("孕", "妊娠", "哺乳", "备孕")),
    ("老年口腔与义齿", ("老年", "老人", "义齿", "全口", "活动假牙")),
    ("牙外伤与急诊", ("外伤", "折断", "脱落", "磕", "急诊", "急性痛", "牙疼")),
    ("口腔黏膜与口腔癌", ("黏膜", "口腔癌", "溃疡", "扁平苔藓", "槟榔", "白斑")),
    ("美白与美观", ("美白", "氟斑牙", "四环素", "贴面", "颜色", "美观")),
    ("术后护理与复查", ("术后", "复查", "复诊", "维护", "注意事项")),
    ("全身疾病与口腔", ("糖尿病", "高血压", "心血管", "孕期", "免疫", "全身")),
    ("用药与抗生素", ("抗生素", "消炎药", "止痛药", "用药", "麻药")),
    ("就诊指引（科室/流程）", ("挂号", "就诊", "科室", "门诊", "预约", "转诊")),
    ("费用与医保", ("费用", "价格", "多少钱", "医保", "报销", "自费")),
    ("常见误区与谣言", ("误区", "谣言", "错误", "不靠谱", "偏方")),
    ("儿童换牙与发育", ("换牙", "恒牙", "萌出", "牙列", "发育")),
]


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    texts = {}
    for r in rows:
        p = OUT_DIR / r[0]
        if p.exists():
            texts[r[0]] = "\n".join(pp.text for pp in Document(str(p)).paragraphs)

    lines = ["# 语料覆盖矩阵", "",
             f"共 {len(rows)} 篇，{sum(int(r[7]) for r in rows):,} 字", "",
             "| 需求维度 | 命中篇数 | 代表文章 |", "| --- | --- | --- |"]
    gaps = []
    for name, kws in DIMENSIONS:
        hits = [r for r in rows if r[0] in texts and any(k in texts[r[0]][:1200] for k in kws)]
        sample = "；".join(r[1][:24] for r in hits[:2]) if hits else "—"
        lines.append(f"| {name} | {len(hits)} | {sample} |")
        if len(hits) < 5:
            gaps.append((name, len(hits)))

    lines += ["", "## 结论", ""]
    if gaps:
        lines.append("以下维度语料偏少，需要补充：")
        for name, n in gaps:
            lines.append(f"- {name}：仅 {n} 篇")
    else:
        lines.append("各维度均有 5 篇以上语料覆盖。")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[-12:]))
    print(f"\n报告：{OUT}")


if __name__ == "__main__":
    main()
