# -*- coding: utf-8 -*-
"""环境自检：确认依赖、目录、模型与配置是否就绪

用法：
    D:\\Anaconda\\envs\\rag_dental\\python.exe scripts\\check_env.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    print("Python:", sys.version.split()[0])
    print("解释器:", sys.executable)

    print("\n--- 依赖 ---")
    for mod in ("pymilvus", "pymupdf", "docx", "torch",
                "transformers", "sentence_transformers",
                "openai", "streamlit", "pandas", "jieba", "rank_bm25"):
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", "ok")
            print(f"[OK]   {mod:<22}{ver}")
        except Exception as exc:  # noqa: BLE001
            print(f"[缺失] {mod:<22}{exc}")

    print("\n--- 目录 ---")
    for sub in ("knowledge", "data", "models", "scripts", "tests", "docs", "logs"):
        p = ROOT / sub
        print(f"[{'OK' if p.exists() else '无'}]   {p}")

    print("\n--- 配置文件 ---")
    for f in ("config.yaml", ".env", ".env.example"):
        p = ROOT / f
        note = "存在" if p.exists() else "缺失"
        print(f"[{note}] {f}")

    env_file = ROOT / ".env"
    if env_file.exists():
        txt = env_file.read_text(encoding="utf-8")
        has_key = "DEEPSEEK_API_KEY=" in txt and txt.split("DEEPSEEK_API_KEY=")[1].splitlines()[0].strip()
        print("API Key 已填写" if has_key else "API Key 仍为空，需要填")


if __name__ == "__main__":
    main()
