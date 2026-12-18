# -*- coding: utf-8 -*-
"""按 knowledge/docx 目录实际文件重建 corpus_manifest.csv（用于 manifest 被覆盖后恢复）

用法：python scripts/rebuild_manifest.py
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import date
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"

from app.organize_rules import classify  # noqa: E402

SEED_PART = {"01": "预防保健", "02": "预防保健", "03": "预防保健", "04": "预防保健",
             "06": "预防保健", "07": "预防保健", "08": "诊疗修复",
             "09": "诊疗修复", "10": "诊疗修复"}


def docx_text(path: Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())


def main() -> None:
    rows = []
    today = date.today().isoformat()
    for f in sorted(OUT_DIR.glob("*.docx")):
        if f.name.startswith("~$"):
            continue
        stem = f.stem
        m = re.match(r"^([0-9]{2}|[KEWMO][0-9]{3})_(.+)$", stem)
        prefix, title = (m.group(1), m.group(2)) if m else ("", stem)
        body = docx_text(f)
        url = ""
        for line in body.split("\n"):
            if line.startswith("来源"):
                url = line.split("：", 1)[-1].strip()
                break
        topic, stage = classify(title, body)
        if prefix in SEED_PART:
            part, level = SEED_PART[prefix], "一级（官方）"
        elif prefix.startswith("O"):
            part, level = topic, "一级（官方/三甲）"
        elif prefix.startswith("W"):
            part, level = "就诊指引", "一级（官方）"
        else:
            part, level = topic, "二级（学会/医院）"
        rows.append([f.name, title, url, part, topic, stage, level,
                     str(len(re.sub(r"\s", "", body))), today])

    with MANIFEST.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "标题", "来源URL", "分区", "主题", "治疗阶段", "可信等级", "字数", "采集日期"])
        w.writerows(rows)

    total = sum(int(r[7]) for r in rows)
    print(f"重建 {len(rows)} 篇，合计 {total} 字")


if __name__ == "__main__":
    main()
