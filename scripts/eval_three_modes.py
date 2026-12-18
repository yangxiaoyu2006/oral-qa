# -*- coding: utf-8 -*-
"""三模式检索对比实验：vector / bm25 / hybrid

与 eval_retrieval.py 使用同一套 90 条真实问法、同一套命中判定关键词，
只替换检索方式，保证对比公平。

用法：python scripts/eval_three_modes.py
输出：docs/三模式对比评测.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import jieba
import numpy as np
from openai import OpenAI
from pymilvus import MilvusClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import (  # noqa: E402
    CHUNKS_PATH, DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, EMBEDDING, MILVUS,
)
from scripts.eval_retrieval import Q  # noqa: E402  同一套问法与命中词

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs" / "三模式对比评测.md"
POOL = 30     # 每一路召回池大小
TOPK = 5      # 评测截断位置
RRF_K = 60


def load_all() -> tuple[list[str], list[str], np.ndarray]:
    client = MilvusClient(uri=MILVUS["uri"])
    client.load_collection(MILVUS["collection"])
    rows: list[dict] = []
    offset = 0
    while True:
        batch = client.query(
            MILVUS["collection"], filter="", output_fields=["id", "text", "source"],
            limit=500, offset=offset,
        )
        if not batch:
            break
        rows.extend(batch)
        offset += len(batch)
    ids = [r["id"] for r in rows]
    # 单独按 id 拉向量（query 返回向量需显式指定）
    vecs = []
    for i in range(0, len(ids), 200):
        part = client.query(
            MILVUS["collection"], filter=f'id in {ids[i:i+200]}',
            output_fields=["id", "vector"],
        )
        m = {r["id"]: r["vector"] for r in part}
        for _id in ids[i:i+200]:
            vecs.append(m[_id])
    texts = [r["text"] for r in rows]
    sources = [r["source"] for r in rows]
    mat = np.asarray(vecs, dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12
    return texts, sources, mat


def embed_queries(queries: list[str]) -> np.ndarray:
    client = OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)
    out: list[list[float]] = []
    for i in range(0, len(queries), 10):
        resp = client.embeddings.create(
            model=EMBEDDING["model_name"], input=queries[i:i + 10],
            encoding_format="float",
        )
        out.extend([d.embedding for d in resp.data])
    mat = np.asarray(out, dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12
    return mat


def rrf(*rankings: list[list[int]]) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking, start=1):
            score[idx] = score.get(idx, 0.0) + 1.0 / (RRF_K + rank)
    return [i for i, _ in sorted(score.items(), key=lambda x: -x[1])]


def evaluate(name: str, order_lists: list[list[int]], texts: list[str],
             sources: list[str]) -> dict:
    hit = {1: 0, 3: 0, 5: 0}
    detail = []
    for (q, keys), order in zip(Q, order_lists):
        top = [texts[i] for i in order[:TOPK]]
        ok = {k: any(any(key in "".join(top[:k]) for key in keys) for _ in [0])
              for k in (1, 3, 5)}
        for k in (1, 3, 5):
            hit[k] += int(ok[k])
        detail.append((q, ok, sources[order[0]]))
    total = len(Q)
    print(f"{name}: Top1 {hit[1]/total:.1%} | Top3 {hit[3]/total:.1%} | Top5 {hit[5]/total:.1%}")
    return {"name": name, "hit": hit, "total": total, "detail": detail}


def main() -> None:
    print("加载向量与文本 ...")
    texts, sources, doc_vecs = load_all()
    print(f"知识块 {len(texts)} 条")
    print("批量向量化问法 ...")
    q_vecs = embed_queries([q for q, _ in Q])

    sims = q_vecs @ doc_vecs.T
    vec_rank = [list(np.argsort(-sims[i])[:POOL]) for i in range(len(Q))]

    corpus = [[w for w in jieba.lcut(t) if w.strip()] for t in texts]
    from rank_bm25 import BM25Okapi
    bm = BM25Okapi(corpus)
    bm_rank = []
    for q, _ in Q:
        s = bm.get_scores([w for w in jieba.lcut(q) if w.strip()])
        bm_rank.append(list(np.argsort(-s)[:POOL]))

    hy_rank = [rrf(v, b) for v, b in zip(vec_rank, bm_rank)]

    res = [
        evaluate("vector", vec_rank, texts, sources),
        evaluate("bm25", bm_rank, texts, sources),
        evaluate("hybrid", hy_rank, texts, sources),
    ]

    total = len(Q)
    lines = [
        "# 三模式检索对比评测", "",
        f"- 问法：{total} 条（与 `检索可用性评测.md` 完全一致）",
        f"- 知识块：{len(texts)} 条",
        f"- 每路召回池：{POOL}；评测截断：Top1/3/5；RRF k={RRF_K}", "",
        "## 总体结果", "",
        "| 检索方式 | Top1 | Top3 | Top5 |",
        "| --- | --- | --- | --- |",
    ]
    for r in res:
        h, t = r["hit"], r["total"]
        lines.append(f"| {r['name']} | {h[1]}/{t} = {h[1]/t:.0%} | {h[3]}/{t} = {h[3]/t:.0%} | {h[5]}/{t} = {h[5]/t:.0%} |")
    lines += ["", "## 逐条对比（Top1 命中情况）", "",
              "| 问法 | vector | bm25 | hybrid |", "| --- | --- | --- | --- |"]
    for i, (q, _) in enumerate(Q):
        mark = lambda ok: "✅" if ok[1] else ("△" if ok[3] else "❌")  # noqa: E731
        lines.append(f"| {q} | {mark(res[0]['detail'][i][1])} | {mark(res[1]['detail'][i][1])} | {mark(res[2]['detail'][i][1])} |")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("报告：", REPORT)


if __name__ == "__main__":
    main()