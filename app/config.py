# -*- coding: utf-8 -*-
"""统一配置：读取项目根目录的 config.yaml

密钥来源按优先级：Streamlit Cloud 的 st.secrets → 环境变量 → 本地 .env
路径若配置成绝对路径但当前机器上不存在（例如换到云端），自动回退到项目根下的同名目录。
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)


def _secret(key: str, default: str = "") -> str:
    """云端优先读 st.secrets，本地退回环境变量"""
    try:
        import streamlit as st

        if key in st.secrets:                       # 未部署时访问 secrets 会抛异常
            value = str(st.secrets[key]).strip()
            if value:
                return value
    except Exception:  # noqa: BLE001
        pass
    return os.getenv(key, default).strip()


with open(ROOT / "config.yaml", "r", encoding="utf-8") as fh:
    CFG = yaml.safe_load(fh)

PATHS = CFG["paths"]
MILVUS = CFG["milvus"]
EMBEDDING = CFG["embedding"]
CHUNKING = CFG["chunking"]
LLM = CFG["llm"]
RETRIEVAL = CFG["retrieval"]
SAFETY = CFG["safety"]
ORG = CFG["org_recommend"]


def _resolve(path_str: str, fallback: Path) -> Path:
    """配置里的绝对路径在别的机器上不存在时，用项目根下的同名目录代替"""
    p = Path(path_str)
    if p.exists():
        return p
    return fallback


KNOWLEDGE_DIR = _resolve(PATHS["knowledge_dir"], ROOT / "knowledge")
DATA_DIR = _resolve(PATHS["data_dir"], ROOT / "data")
LOGS_DIR = _resolve(PATHS["logs_dir"], ROOT / "logs")
MODEL_DIR = _resolve(PATHS["model_dir"], ROOT / "models")
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"

# 机构表同样支持整体迁移
if not Path(ORG["file"]).exists():
    ORG["file"] = str(DATA_DIR / "organizations.csv")

# 百炼 / DeepSeek 密钥
DASHSCOPE_API_KEY = _secret("DASHSCOPE_API_KEY")
DASHSCOPE_BASE_URL = _secret(
    "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
LLM["base_url"] = DASHSCOPE_BASE_URL

# 部署到云端后填上公网网址，侧边栏二维码就会指向它；留空则用局域网地址
PUBLIC_URL = _secret("PUBLIC_URL").rstrip("/")