# -*- coding: utf-8 -*-
"""检查百炼（DashScope）接口是否可用：对话 + 向量化

用法：D:\\Anaconda\\envs\\rag_dental\\python.exe scripts\\check_api.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

key = os.getenv("DASHSCOPE_API_KEY", "")
base = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
print("Key 前缀:", (key[:7] + "..." + key[-4:]) if key else "未读取到")
print("Base URL:", base)

client = OpenAI(api_key=key, base_url=base)

print("\n--- 对话接口 ---")
try:
    r = client.chat.completions.create(
        model="qwen-plus",
        messages=[{"role": "user", "content": "用一句话说明牙菌斑是什么。"}],
        temperature=0.2,
        max_tokens=200,
    )
    print("[OK]", r.choices[0].message.content.strip()[:120])
except Exception as exc:  # noqa: BLE001
    print("[失败]", type(exc).__name__, str(exc)[:200])

print("\n--- 向量化接口 ---")
try:
    e = client.embeddings.create(model="text-embedding-v3", input=["牙齿表面形成的菌斑会分解糖产酸"])
    vec = e.data[0].embedding
    print(f"[OK] 维度={len(vec)}  前3个值={[round(v, 4) for v in vec[:3]]}")
except Exception as exc:  # noqa: BLE001
    print("[失败]", type(exc).__name__, str(exc)[:200])
