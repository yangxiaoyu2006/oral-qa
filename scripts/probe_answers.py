# -*- coding: utf-8 -*-
"""抽查：对高难/易错问法打印 Top1-Top3 片段，人工判断是否真的能回答"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jieba
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks.jsonl"

Q = [
    "补的牙掉了怎么办",
    "看牙大概要花多少钱",
    "拍牙片辐射大吗",
    "老人牙根蛀了怎么处理",
    "美白后多久不能喝咖啡",
    "拔牙后多久能吃东西",
    "牙疼吃什么消炎药",
    "隐形矫正和钢牙套怎么选",
    "牙齿被撞松了要固定多久",
    "根管治疗要做几次",
    "种植牙能用多久",
    "口腔白斑会癌变吗",
    "哺乳期能打麻药拔牙吗",
    "洗牙能把牙洗白吗",
    "孩子换牙顺序是怎样的",
]


def tokens(s: str) -> list[str]:
    return [w for w in jieba.lcut(re.sub(r"\s+", "", s)) if w.strip()]


def main() -> None:
    rows = [json.loads(line) for line in CHUNKS.open(encoding="utf-8")]
    bm25 = BM25Okapi([tokens(r["text"]) for r in rows])
    for q in Q:
        order = bm25.get_scores(tokens(q)).argsort()[::-1][:3]
        print("=" * 70)
        print("【问】", q)
        for rank, idx in enumerate(order, 1):
            r = rows[idx]
            text = re.sub(r"\s+", " ", r["text"])[:180]
            print(f"  Top{rank} {r['source']}：{text}")
    print("=" * 70)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
