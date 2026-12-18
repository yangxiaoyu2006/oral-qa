# -*- coding: utf-8 -*-
"""生成论文插图：系统总体架构图、知识库构建流程图"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib import font_manager

OUT = Path(r"D:\毕业设计\data\figs")
OUT.mkdir(parents=True, exist_ok=True)

for name in ("Microsoft YaHei", "SimHei", "SimSun"):
    try:
        font_manager.findfont(name, fallback_to_default=False)
        plt.rcParams["font.sans-serif"] = [name]
        break
    except Exception:
        continue
plt.rcParams["axes.unicode_minus"] = False

INK = "#1F3A3D"
MAIN = "#0F6B7A"
LIGHT = "#E6F3F4"
MID = "#BEE0E3"


def box(ax, x, y, w, h, text, fc=LIGHT, ec=MAIN, fs=11, bold=False, r=0.06):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={r}",
                       linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=INK, zorder=3, linespacing=1.5,
            fontweight="bold" if bold else "normal")


def arrow(ax, x1, y1, x2, y2, color=MAIN):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                 linewidth=1.2, color=color, zorder=1))


def fig_arch():
    fig, ax = plt.subplots(figsize=(9.2, 6.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

    # 用户层
    box(ax, 0.6, 8.55, 8.8, 0.95, "", fc="#FFFFFF")
    ax.text(0.95, 9.02, "用户层", fontsize=12, color=MAIN, fontweight="bold", va="center")
    box(ax, 2.3, 8.72, 2.6, 0.6, "电脑浏览器（本机）", fc=LIGHT, fs=10)
    box(ax, 5.3, 8.72, 3.4, 0.6, "手机扫码（内外网均可）", fc=LIGHT, fs=10)

    # 交互层
    box(ax, 0.6, 6.6, 8.8, 1.35, "", fc="#FFFFFF")
    ax.text(0.95, 7.2, "交互层", fontsize=12, color=MAIN, fontweight="bold", va="center")
    box(ax, 2.3, 7.35, 6.4, 0.42, "提问输入 · 回答卡片 · 依据折叠 · 示例问题常驻", fs=10)
    box(ax, 2.3, 6.75, 6.4, 0.42, "Streamlit 单页对话界面（含移动端适配）", fs=10, bold=True)

    # 服务层
    box(ax, 0.6, 3.55, 8.8, 2.55, "", fc="#FFFFFF")
    ax.text(0.95, 4.85, "服务层", fontsize=12, color=MAIN, fontweight="bold", va="center")
    box(ax, 2.3, 4.75, 2.0, 0.85, "关键词检索\nBM25", fs=10)
    box(ax, 4.45, 4.75, 2.0, 0.85, "语义检索\n向量相似度", fs=10)
    box(ax, 6.6, 4.75, 2.1, 0.85, "融合排序\nRRF（k=60）", fs=10, fc=MID)
    box(ax, 2.3, 3.75, 3.05, 0.8, "生成模块\nqwen-plus + 科普提示词", fs=10, fc=MID)
    box(ax, 5.6, 3.75, 3.1, 0.8, "安全兜底\n急症提醒 · 科普声明", fs=10)

    # 数据层
    box(ax, 0.6, 1.15, 8.8, 1.95, "", fc="#FFFFFF")
    ax.text(0.95, 2.0, "数据层", fontsize=12, color=MAIN, fontweight="bold", va="center")
    box(ax, 2.3, 1.95, 2.0, 0.75, "Milvus 向量库\n1006 个知识块", fs=9.5)
    box(ax, 4.45, 1.95, 2.0, 0.75, "分块原文\nchunks.jsonl", fs=9.5)
    box(ax, 6.6, 1.95, 2.1, 0.75, "医疗机构库\n146 家", fs=9.5)
    box(ax, 2.3, 1.3, 6.4, 0.45, "167 篇官方科普资料（约 29.2 万字）", fs=10, fc="#FFFFFF")

    arrow(ax, 5.0, 8.5, 5.0, 8.0)
    arrow(ax, 5.0, 6.55, 5.0, 6.15)
    arrow(ax, 5.0, 4.6, 5.0, 4.6)
    arrow(ax, 5.0, 3.15, 5.0, 3.5)
    ax.text(5.15, 6.33, "提问", fontsize=9.5, color=MAIN)
    ax.text(5.15, 3.12, "召回", fontsize=9.5, color=MAIN)
    arrow(ax, 4.3, 5.6, 4.3, 4.75, color=MAIN)
    arrow(ax, 6.5, 5.6, 7.6, 4.75, color=MAIN)

    plt.tight_layout()
    fig.savefig(OUT / "fig_arch.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_flow():
    fig, ax = plt.subplots(figsize=(9.2, 2.9))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3); ax.axis("off")
    steps = ["资料采集\n31 个官方站点", "清洗去噪\n去导航与广告", "主题标注\n三线 15 分区",
             "分块处理\n400/60/40", "向量化入库\n1006 块"]
    w, h, gap = 1.62, 1.1, 0.35
    x = 0.35
    for i, s in enumerate(steps):
        box(ax, x, 1.0, w, h, s, fs=9.5, fc=MID if i in (3, 4) else LIGHT)
        if i < len(steps) - 1:
            arrow(ax, x + w + 0.03, 1.55, x + w + gap - 0.03, 1.55)
        x += w + gap
    ax.text(0.35, 0.45, "输出：167 篇正文 + 段级索引，供检索模块直接加载",
            fontsize=9.5, color=INK)
    plt.tight_layout()
    fig.savefig(OUT / "fig_flow.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_arch()
    fig_flow()
    print("done", OUT)