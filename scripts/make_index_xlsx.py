# -*- coding: utf-8 -*-
"""生成可直接翻阅的 Excel 索引：语料索引 + 分区统计 + 来源说明"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INDEX_CSV = ROOT / "data" / "语料索引.csv"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
OUT = ROOT / "data" / "语料索引.xlsx"

idx = pd.read_csv(INDEX_CSV, encoding="utf-8-sig")
man = pd.read_csv(MANIFEST, encoding="utf-8-sig")

stat = (man.groupby("分区")
        .agg(篇数=("文件", "count"), 总字数=("字数", "sum"))
        .reset_index()
        .sort_values("总字数", ascending=False))
stat["平均字数"] = (stat["总字数"] / stat["篇数"]).round(0).astype(int)

stage = (man.groupby("治疗阶段")
         .agg(篇数=("文件", "count"), 总字数=("字数", "sum"))
         .reset_index()
         .sort_values("总字数", ascending=False))

summary = pd.DataFrame({
    "项目": ["语料篇数", "总字数", "篇均字数", "最长篇", "最短篇", "主题分区数", "采集日期"],
    "数值": [len(man), int(man["字数"].sum()), int(man["字数"].mean()),
             int(man["字数"].max()), int(man["字数"].min()),
             man["分区"].nunique(), str(man["采集日期"].max())],
})

with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
    summary.to_excel(writer, sheet_name="总览", index=False)
    stat.to_excel(writer, sheet_name="分区统计", index=False)
    stage.to_excel(writer, sheet_name="阶段分布", index=False)
    idx.to_excel(writer, sheet_name="语料索引", index=False)

    ws = writer.sheets["语料索引"]
    widths = [6, 46, 16, 12, 9, 10, 44, 60]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w

print(f"已生成：{OUT}")
print(f"{len(man)} 篇 / {int(man['字数'].sum())} 字")
