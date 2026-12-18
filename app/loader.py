# -*- coding: utf-8 -*-
"""文档解析：把 参考资料 目录下的 PDF / Word / TXT / Markdown 统一读成纯文本"""
from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
from docx import Document

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}
# raw_txt 是语料的纯文本底稿，来源清单 是说明文件，都不入库，避免重复
EXCLUDE_DIRS = {"原始文本", "raw_txt"}
EXCLUDE_FILES = {"来源清单.md"}


def _read_pdf(path: Path) -> str:
    parts = []
    with fitz.open(str(path)) as doc:
        for page in doc:
            parts.append(page.get_text("text"))
    return "\n".join(parts)


def _read_docx(path: Path) -> str:
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(parts)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def read_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(path)
    if suffix == ".docx":
        return _read_docx(path)
    if suffix in (".txt", ".md"):
        return _read_text(path)
    raise ValueError(f"暂不支持的文件类型：{suffix}")


def clean_text(text: str) -> str:
    lines = []
    for line in text.replace("\u3000", " ").splitlines():
        line = " ".join(line.split())
        lines.append(line)
    return "\n".join(line for line in lines if line)


def load_documents(root: str | Path) -> list[dict]:
    """递归读取目录，返回 [{source, path, file_type, text, chars}]"""
    root = Path(root)
    docs: list[dict] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        if path.name in EXCLUDE_FILES:
            continue
        if any(part in EXCLUDE_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        try:
            text = clean_text(read_file(path))
        except Exception as exc:  # 单个文件失败不影响整体
            print(f"[跳过] {path.name}：{exc}")
            continue
        if len(text) < 50:
            print(f"[跳过] {path.name}：正文过短（{len(text)} 字）")
            continue
        docs.append({
            "source": path.stem,
            "path": str(path),
            "file_type": path.suffix.lower().lstrip("."),
            "text": text,
            "chars": len(text),
        })
    return docs


if __name__ == "__main__":
    from config import KNOWLEDGE_DIR  # 简单自测：python -m app.loader
    items = load_documents(KNOWLEDGE_DIR)
    for it in items:
        print(f"{it['source']}  {it['file_type']}  {it['chars']} 字")
    print(f"共 {len(items)} 篇，{sum(i['chars'] for i in items)} 字")
