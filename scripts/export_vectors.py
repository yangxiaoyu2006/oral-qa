# -*- coding: utf-8 -*-
"""把 Milvus 里的向量导出成单个 .npy，供云端用内存检索

输出：
    data/vectors.npy       shape (N, 1024) float32，行顺序与 chunks.jsonl 完全一致，已 L2 归一化
    data/vector_ids.json   对应的 chunk_id 列表，用于自检

用法（先停掉 streamlit，Milvus Lite 不允许两个进程同时开）：
    python scripts/export_vectors.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import CHUNKS_PATH, MILVUS  # noqa: E402

from pymilvus import MilvusClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_VEC = ROOT / "data" / "vectors.npy"
OUT_IDS = ROOT / "data" / "vector_ids.json"


def main() -> None:
    chunks = [json.loads(line) for line in CHUNKS_PATH.open(encoding="utf-8")]
    client = MilvusClient(uri=MILVUS["uri"])
    client.load_collection(MILVUS["collection"])

    rows: list[dict] = []
    offset = 0
    while True:
        batch = client.query(
            MILVUS["collection"], filter="", output_fields=["id", "vector"],
            limit=400, offset=offset,
        )
        if not batch:
            break
        rows.extend(batch)
        offset += len(batch)
        print(f"  已取 {offset} 条", flush=True)

    vec_of = {r["id"]: r["vector"] for r in rows}
    missing = [c["chunk_id"] for c in chunks if c["chunk_id"] not in vec_of]
    if missing:
        raise SystemExit(f"有 {len(missing)} 个 chunk 在 Milvus 里找不到向量，例如 {missing[:3]}")

    mat = np.asarray([vec_of[c["chunk_id"]] for c in chunks], dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12

    OUT_VEC.parent.mkdir(parents=True, exist_ok=True)
    np.save(OUT_VEC, mat)
    OUT_IDS.write_text(json.dumps([c["chunk_id"] for c in chunks], ensure_ascii=False),
                       encoding="utf-8")
    print(f"向量矩阵 {mat.shape}，{OUT_VEC.stat().st_size / 1024 / 1024:.2f} MB → {OUT_VEC}")


if __name__ == "__main__":
    main()