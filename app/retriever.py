# -*- coding: utf-8 -*-
"""混合检索：向量 + 关键词（BM25）+ RRF 融合

三种模式，便于论文做对比实验：
    vector  —— 仅语义检索
    bm25    —— 仅关键词检索
    hybrid  —— RRF 融合（默认）

向量后端有两种，自动选择：
    data/vectors.npy 存在  → 内存矩阵检索（云端部署用，无需 Milvus）
    否则                  → Milvus Lite 本地文件检索
两者用的是同一批向量、同一套余弦相似度，排序结果一致。
"""
from __future__ import annotations

import json
from functools import lru_cache

import jieba
import numpy as np
from openai import OpenAI

from app.config import (
    CHUNKS_PATH, DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DATA_DIR, EMBEDDING, MILVUS,
    RETRIEVAL,
)

VECTORS_PATH = DATA_DIR / "vectors.npy"


@lru_cache(maxsize=1)
def _chunks() -> list[dict]:
    return [json.loads(line) for line in CHUNKS_PATH.open(encoding="utf-8")]


@lru_cache(maxsize=1)
def _bm25():
    from rank_bm25 import BM25Okapi
    corpus = [[w for w in jieba.lcut(r["text"]) if w.strip()] for r in _chunks()]
    return BM25Okapi(corpus)


@lru_cache(maxsize=1)
def _matrix() -> np.ndarray | None:
    """内存向量矩阵：行顺序与 chunks.jsonl 严格一致，已 L2 归一化"""
    if not VECTORS_PATH.exists():
        return None
    mat = np.load(VECTORS_PATH).astype(np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12
    return mat / norms


@lru_cache(maxsize=1)
def _milvus():
    from pymilvus import MilvusClient  # 延迟导入：云端走内存检索时不需要这个包
    client = MilvusClient(uri=MILVUS["uri"])
    try:
        client.load_collection(MILVUS["collection"])
    except Exception:  # noqa: BLE001
        pass  # 已加载或集合不存在时忽略，搜索阶段会给出明确报错
    return client


@lru_cache(maxsize=1)
def _openai() -> OpenAI:
    return OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)


def _embed_query(text: str) -> list[float]:
    resp = _openai().embeddings.create(
        model=EMBEDDING["model_name"], input=[text], encoding_format="float")
    return resp.data[0].embedding


def search_vector(query: str, top_k: int) -> list[dict]:
    """语义检索。有 vectors.npy 就走内存矩阵，否则回退 Milvus"""
    query_vec = np.asarray(_embed_query(query), dtype=np.float32)
    mat = _matrix()
    if mat is not None:
        query_vec /= np.linalg.norm(query_vec) + 1e-12
        sims = mat @ query_vec                     # 双方都已归一，点积即余弦
        order = np.argsort(-sims)[:top_k]
        rows = _chunks()
        return [{
            "chunk_id": rows[i]["chunk_id"],
            "text": rows[i]["text"],
            "source": rows[i]["source"],
            "score": float(sims[i]),
        } for i in order]

    hits = _milvus().search(
        MILVUS["collection"],
        data=[query_vec.tolist()],
        anns_field="vector",
        limit=top_k,
        output_fields=["text", "source"],
    )
    return [{
        "chunk_id": h["id"],
        "text": h["entity"]["text"],
        "source": h["entity"]["source"],
        "score": float(h["distance"]),
    } for h in hits[0]]


SYN = {
    "补牙": ["充填", "充填物", "龋洞"],
    "补的牙": ["充填体", "充填物", "脱落"],
    "种牙": ["种植", "种植体"],
    "洗牙": ["洁治", "洁牙"],
    "洗白": ["美白", "漂白"],
    "变白": ["美白", "漂白"],
    "拔牙": ["拔除"],
    "牙疼": ["牙痛", "疼痛", "牙髓炎"],
    "蛀牙": ["龋齿", "龋病", "虫牙"],
    "牙缝": ["邻面", "牙间隙"],
    "智齿": ["第三磨牙", "阻生"],
    "牙套": ["矫治器", "正畸"],
    "镶牙": ["义齿", "修复"],
    "牙神经": ["牙髓"],
    "消炎药": ["抗生素", "抗菌药"],
    "拍片": ["X线", "CBCT", "放射"],
    "多少钱": ["费用", "价格", "收费"],
    "花多少": ["费用", "价格"],
    "掉了": ["脱落", "崩脱"],
    "牙根": ["根面"],
    "洞": ["龋洞", "龋齿", "牙体缺损", "充填"],
    "中间": ["邻面", "咬合面"],
}


def _expand(query: str) -> list[str]:
    base = [w for w in jieba.lcut(query) if w.strip()]
    extra = [add for key, adds in SYN.items() if key in query for add in adds]
    return base + extra


def search_bm25(query: str, top_k: int) -> list[dict]:
    tokens = _expand(query)
    scores = _bm25().get_scores(tokens)
    for i, r in enumerate(_chunks()):
        title_hit = sum(1 for t in tokens if len(t) >= 2 and t in r["source"])
        if title_hit:
            scores[i] *= 1 + 0.5 * min(title_hit, 3) / 3
    order = scores.argsort()[::-1][:top_k]
    rows = _chunks()
    return [{
        "chunk_id": rows[i]["chunk_id"],
        "text": rows[i]["text"],
        "source": rows[i]["source"],
        "score": float(scores[i]),
    } for i in order]


def _rrf(lists: list[list[dict]], k: int = 60) -> list[dict]:
    fused: dict[str, dict] = {}
    for lst in lists:
        for rank, item in enumerate(lst, 1):
            key = item["chunk_id"]
            entry = fused.setdefault(key, {**item, "score": 0.0})
            entry["score"] += 1.0 / (k + rank)
    return sorted(fused.values(), key=lambda x: x["score"], reverse=True)


def retrieve(query: str, top_k: int = 5, mode: str = "hybrid") -> list[dict]:
    """返回 top_k 个片段，score 已按所选模式归一"""
    if mode == "vector":
        return search_vector(query, top_k)
    if mode == "bm25":
        return search_bm25(query, top_k)
    shortlist = max(top_k * 3, 15)
    dense = search_vector(query, shortlist)
    sparse = search_bm25(query, shortlist)
    fused = _rrf([dense, sparse], k=RETRIEVAL["rrf_k"])
    picked, used = [], {}
    for item in fused:
        src = item["source"]
        if used.get(src, 0) >= 2:      # 同一篇最多两块，避免上下文被单篇占满
            continue
        used[src] = used.get(src, 0) + 1
        picked.append(item)
        if len(picked) >= top_k:
            break
    return picked
