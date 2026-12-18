# -*- coding: utf-8 -*-
"""文本分块：按段落聚合到 300～500 字、相邻块重叠 50～80 字"""
from __future__ import annotations


def _split_long(paragraph: str, size: int) -> list[str]:
    """单段超过 size 时按句号切分"""
    pieces, buf = [], ""
    for sentence in paragraph.replace("。", "。\x00").split("\x00"):
        if len(buf) + len(sentence) > size and buf:
            pieces.append(buf)
            buf = sentence
        else:
            buf += sentence
    if buf:
        pieces.append(buf)
    return pieces


def split_text(text: str, source: str, chunk_size: int = 400,
               overlap: int = 60, min_len: int = 40) -> list[dict]:
    """把整篇文本切成检索用的小块"""
    raw = [p.strip() for p in text.split("\n") if p.strip()]
    # 剔除语料头部的来源/采集日期/用途等元数据行，避免检索被日期和 URL 噪声干扰
    paragraphs = [p for p in raw if not p.startswith(("来源：", "采集日期：", "用途：", "来源:", "采集日期:", "用途:"))]
    # 标题行（如“一、总体要求”）保留在前一块末尾，帮助模型判断上下文
    units = []
    for p in paragraphs:
        if len(p) > chunk_size:
            units.extend(_split_long(p, chunk_size))
        else:
            units.append(p)

    chunks: list[dict] = []
    buf = ""
    for unit in units:
        if len(buf) + len(unit) <= chunk_size:
            buf = f"{buf}\n{unit}" if buf else unit
            continue
        if len(buf) >= min_len:
            chunks.append(buf)
        tail = buf[-overlap:] if overlap and len(buf) > overlap else ""
        buf = f"{tail}\n{unit}" if tail else unit
    if len(buf) >= min_len:
        chunks.append(buf)

    return [{
        "chunk_id": f"{source}#{i:03d}",
        "source": source,
        "text": c,
        "chars": len(c),
    } for i, c in enumerate(chunks, 1)]
