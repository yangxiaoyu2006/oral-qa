# -*- coding: utf-8 -*-
"""离线问答测试：BM25 检索 → qwen-plus 生成（仅依据检索到的语料）

用法：
    python scripts/ask_once.py "补牙后一咬就疼正常吗"
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import jieba
import requests
from dotenv import load_dotenv
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks.jsonl"

SYSTEM = (
    "你是口腔健康科普问答助手。只能依据下面提供的资料回答，不得编造资料中没有的数据、药名或价格。"
    "回答要求：先用一两句话给出直接结论；再分点说明怎么做或为什么，涉及数字（时间、剂量、频率）时照抄资料；"
    "资料不足时明确说“现有资料未覆盖这一点”，并给出安全的就诊建议；结尾不要罗列参考文献编号，"
    "引用来源由系统另行输出。不要使用 markdown 标题，可用短段落和“- ”列表。"
)


def tokens(s: str) -> list[str]:
    return [w for w in jieba.lcut(re.sub(r"\s+", "", s)) if w.strip()]


SYN = {
    "补牙": ["充填", "充填物", "龋洞"],
    "补的牙": ["充填体", "充填物", "脱落"],
    "种牙": ["种植", "种植牙", "种植体"],
    "洗牙": ["洁治", "洁牙"],
    "拔牙": ["拔除"],
    "牙疼": ["牙痛", "疼痛", "牙髓炎"],
    "蛀牙": ["龋齿", "龋病", "虫牙"],
    "牙缝": ["邻面", "牙间隙"],
    "智齿": ["第三磨牙", "阻生"],
    "牙套": ["矫治器", "正畸"],
    "镶牙": ["义齿", "修复"],
    "牙神经": ["牙髓"],
    "消炎药": ["抗生素", "抗菌药"],
    "拍片": ["X线", "X光", "CBCT", "放射"],
    "多少钱": ["费用", "价格", "收费"],
    "掉了": ["脱落", "崩脱"],
    "牙根": ["根面"],
    "洗白": ["美白", "漂白", "色素"],
    "变白": ["美白", "漂白"],
    "洞": ["龋洞", "龋齿", "龋坏", "缺损", "充填"],
    "穿了个洞": ["龋洞", "龋坏", "牙体缺损"],
    "中间": ["邻面", "咬合面"],
    "洞": ["龋洞", "补牙", "充填"],
    "牙洞": ["龋洞", "充填", "补牙"],
    "补": ["补牙", "充填"],
    "中间": ["邻面"],
    "穿": ["穿孔"],
}

STOP = set("的 了 吗 呢 吧 啊 我 你 他 她 它 是 有 在 个 上 下 这 那 要 不 能 会 就 都 也 很 太 还 又 把 被 让 给 对 从 到 和 与 或 而 但 如果 因为 所以 怎么 什么 怎样 如何 多少 可以 要不要 是不是 一下 一个 有点 感觉 最近 现在".split())

DIGITS = set("0123456789")


def expand(question: str) -> list[str]:
    base = [t for t in tokens(question) if len(t) >= 2 or t in DIGITS]
    base = [t for t in base if t not in STOP]
    q_tokens = base * 2          # 原句词权重加倍，避免同义词把排序带偏
    for key, adds in SYN.items():
        if key in question:
            q_tokens.extend(adds)
    return q_tokens or tokens(question)


def retrieve(question: str, top_k: int = 5) -> list[dict]:
    rows = [json.loads(line) for line in CHUNKS.open(encoding="utf-8")]
    q_tokens = expand(question)
    bm25 = BM25Okapi([tokens(r["text"]) for r in rows])
    scores = bm25.get_scores(q_tokens)
    # 标题命中加权：问法里的核心词出现在文件名中，说明这篇更可能就是答案来源
    for i, r in enumerate(rows):
        hit = sum(1 for t in q_tokens if len(t) >= 2 and t in r["source"])
        if hit:
            scores[i] *= 1 + 0.5 * min(hit, 3) / 3
    order = scores.argsort()[::-1]
    picked, used = [], {}
    for idx in order:
        src = rows[idx]["source"]
        if used.get(src, 0) >= 2:          # 同一篇最多取两块，避免上下文被单篇占满
            continue
        used[src] = used.get(src, 0) + 1
        picked.append(rows[idx])
        if len(picked) >= top_k:
            break
    return picked


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or "补牙后一咬就疼正常吗"
    hits = retrieve(question)

    load_dotenv(ROOT / ".env")
    key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    base = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")

    context = "\n\n".join(
        f"【资料{i}】文件：{h['source']}\n{h['text']}" for i, h in enumerate(hits, 1)
    )
    print("=" * 72)
    print("【问】", question)
    print("【检索到】")
    for i, h in enumerate(hits, 1):
        print(f"  {i}. {h['source']}")
    print("-" * 72)

    if not key:
        print("未读取到 DASHSCOPE_API_KEY，仅输出检索片段。")
        for h in hits:
            print(h["text"][:400], "\n")
        return

    payload = {
        "model": "qwen-plus",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"},
        ],
        "temperature": 0.2,
        "max_tokens": 800,
    }
    resp = requests.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=90,
    )
    if resp.status_code != 200:
        print("接口返回", resp.status_code, resp.text[:200])
        print("-" * 72)
        print("以下仅输出检索片段：")
        for i, h in enumerate(hits, 1):
            print(f"【资料{i}】{h['source']}\n{h['text'][:400]}\n")
        return
    answer = resp.json()["choices"][0]["message"]["content"].strip()
    print("【答】\n" + answer)
    print("-" * 72)
    print("【引用来源】")
    for h in hits:
        print("  -", h["source"])
    print("=" * 72)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
