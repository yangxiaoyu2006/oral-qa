# -*- coding: utf-8 -*-
"""对比精简前后回答长度与可读性"""
import sys
from pathlib import Path

sys.path.insert(0, r"D:\毕业设计")

from app.generator import answer  # noqa: E402

QS = [
    "牙疼吃阿莫西林行吗",
    "牙齿有点松是不是要拔",
    "孩子门牙磕掉了还能长回来吗",
]

for q in QS:
    r = answer(q, top_k=5, mode="hybrid", with_org=False)
    t = r["answer"]
    print("=" * 60)
    print("Q:", q)
    print("字数:", len(t))
    print(t)
    print()