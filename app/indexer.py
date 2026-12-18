# -*- coding: utf-8 -*-
"""向量化入库：chunks.jsonl → 百炼 text-embedding-v3 → Milvus Lite

用法：
    python -m app.indexer            # 全量重建
    python -m app.indexer --resume   # 断点续建（已入库块数不清零）
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from openai import OpenAI
from pymilvus import DataType, MilvusClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import CHUNKS_PATH, DATA_DIR, DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, EMBEDDING, MILVUS  # noqa: E402


def make_client() -> MilvusClient:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return MilvusClient(uri=MILVUS["uri"])


def recreate(client: MilvusClient) -> None:
    name = MILVUS["collection"]
    if client.has_collection(name):
        client.drop_collection(name)
    schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
    schema.add_field("id", DataType.VARCHAR, is_primary=True, max_length=64)
    schema.add_field("vector", DataType.FLOAT_VECTOR, dim=EMBEDDING["dimension"])
    schema.add_field("text", DataType.VARCHAR, max_length=4096)
    schema.add_field("source", DataType.VARCHAR, max_length=512)
    params = client.prepare_index_params()
    # Milvus Lite 只稳定支持 FLAT/AUTOINDEX，1000 级向量用 FLAT 足够
    params.add_index(field_name="vector", index_type="FLAT", metric_type=MILVUS["metric"])
    client.create_collection(name, schema=schema, index_params=params)


def embed_batch(openai: OpenAI, texts: list[str]) -> list[list[float]]:
    for attempt in range(4):
        try:
            resp = openai.embeddings.create(
                model=EMBEDDING["model_name"], input=texts, encoding_format="float")
            return [item.embedding for item in resp.data]
        except Exception as exc:  # noqa: BLE001
            wait = 2 ** attempt
            print(f"[重试 {attempt + 1}] {exc}，等待 {wait}s")
            time.sleep(wait)
    raise RuntimeError("embedding 连续失败")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    if not CHUNKS_PATH.exists():
        raise SystemExit(f"找不到分块文件：{CHUNKS_PATH}")
    rows = [json.loads(line) for line in CHUNKS_PATH.open(encoding="utf-8")]
    print(f"待入库 {len(rows)} 块")

    if not DASHSCOPE_API_KEY:
        raise SystemExit("DASHSCOPE_API_KEY 为空，检查 .env")

    client = make_client()
    if args.resume and client.has_collection(MILVUS["collection"]):
        done = client.get_collection_stats(MILVUS["collection"])["row_count"]
        print(f"断点续建，已有 {done} 块")
        rows = rows[done:]
    else:
        recreate(client)

    openai = OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)
    batch = int(EMBEDDING["batch_size"])
    inserted = 0
    for start in range(0, len(rows), batch):
        part = rows[start:start + batch]
        vectors = embed_batch(openai, [r["text"] for r in part])
        payload = [{
            "id": r["chunk_id"],
            "vector": vec,
            "text": r["text"],
            "source": r["source"],
        } for r, vec in zip(part, vectors)]
        client.insert(MILVUS["collection"], payload)
        inserted += len(payload)
        print(f"  {inserted}/{len(rows)}")
    print(f"入库完成：{client.get_collection_stats(MILVUS['collection'])['row_count']} 块")


if __name__ == "__main__":
    main()
