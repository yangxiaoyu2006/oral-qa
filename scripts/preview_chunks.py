# -*- coding: utf-8 -*-
"""解析 参考资料 并切块，输出统计结果与 data/chunks.jsonl"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import KNOWLEDGE_DIR, DATA_DIR, CHUNKING
from app.loader import load_documents
from app.chunker import split_text


def main() -> None:
    docs = load_documents(KNOWLEDGE_DIR)
    all_chunks = []
    for doc in docs:
        chunks = split_text(
            doc["text"], doc["source"],
            chunk_size=CHUNKING["chunk_size"],
            overlap=CHUNKING["chunk_overlap"],
            min_len=CHUNKING["min_chunk_len"],
        )
        all_chunks.extend(chunks)
        print(f"{doc['source']}（{doc['file_type']}）：{doc['chars']} 字 → {len(chunks)} 块")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out = DATA_DIR / "chunks.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for c in all_chunks:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    avg = sum(c["chars"] for c in all_chunks) / max(len(all_chunks), 1)
    print(f"\n共 {len(docs)} 篇，{sum(d['chars'] for d in docs)} 字，{len(all_chunks)} 块，平均 {avg:.0f} 字/块")
    print(f"分块结果：{out}")
    if all_chunks:
        print("\n示例块：\n" + all_chunks[0]["text"][:200])


if __name__ == "__main__":
    main()
