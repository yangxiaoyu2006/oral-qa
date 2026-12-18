# -*- coding: utf-8 -*-
"""Streamlit 单页界面：提问 → 混合检索 → 生成 → 来源与机构推荐

启动：
    D:\\Anaconda\\envs\\rag_dental\\Scripts\\streamlit run app/ui.py
"""
from __future__ import annotations

import html
import io
import re
import socket
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import ORG, PUBLIC_URL, SAFETY  # noqa: E402
from app.generator import answer  # noqa: E402

st.set_page_config(page_title="口腔健康科普问答", page_icon="🦷", layout="centered")


@st.cache_data(ttl=300, show_spinner=False)
def lan_url(port: int = 8501) -> str | None:
    """取本机局域网地址，供手机同一 Wi-Fi 下访问"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.6)
        s.connect(("223.5.5.5", 80))
        ip = s.getsockname()[0]
        s.close()
    except Exception:  # noqa: BLE001
        return None
    if not ip or ip.startswith("127."):
        return None
    return f"http://{ip}:{port}"


@st.cache_data(ttl=300, show_spinner=False)
def make_qr(text: str):
    """把访问地址生成二维码图片"""
    try:
        import qrcode
    except Exception:  # noqa: BLE001
        return None
    qr = qrcode.QRCode(border=2, box_size=8)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f6b7a", back_color="white").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

CSS = """
<style>
html, body, [class*="css"] {
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
}
.stApp {background: #f7fbfc;}
#MainMenu, footer, header {visibility: hidden;}
/* 隐藏 Streamlit 云端自带的右下角悬浮按钮（Manage app / 菜单 / 运行状态） */
[data-testid="stToolbar"],
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stStatusWidget"],
[data-testid="stDecoration"],
[data-testid="stHeaderActionElements"],
.stAppDeployButton,
.stDeployButton,
#stDecoration {
  display: none !important; visibility: hidden !important;
  width: 0 !important; height: 0 !important; opacity: 0 !important;
}
.block-container {max-width: 820px; padding-top: 1.6rem; padding-bottom: 2rem;}

/* 顶部标题：去掉副标题与标签，只留一行 */
.hero {
  display: flex; align-items: center; gap: 12px;
  padding: 6px 2px 18px;
  border-bottom: 1px solid #e8f1f4;
  margin-bottom: 22px;
}
.hero .logo {
  width: 38px; height: 38px; border-radius: 12px; flex: none;
  background: linear-gradient(135deg, #0f6b7a 0%, #17a2a6 100%);
  color: #fff; font-size: 1.05rem; display: flex;
  align-items: center; justify-content: center;
  box-shadow: 0 6px 14px rgba(15, 107, 122, .25);
}
.hero h1 {font-size: 1.34rem; margin: 0; color: #123a47; font-weight: 700; letter-spacing: .3px;}
.hero .spacer {flex: 1;}
.hero .mark {font-size: .74rem; color: #8aa6b0; letter-spacing: .5px;}

/* 欢迎区 */
.welcome {text-align: center; padding: 34px 0 10px;}
.welcome .big {font-size: 1.15rem; color: #123a47; font-weight: 600;}
.welcome .sub {font-size: .86rem; color: #7d98a3; margin-top: 6px;}

/* 回答卡片 */
.card {
  background: #fff; border: 1px solid #e6eff3; border-radius: 14px;
  padding: 18px 20px; box-shadow: 0 4px 14px rgba(24, 87, 108, .05);
  margin: 2px 0 10px;
}
.card p {margin: 0 0 9px; line-height: 1.9; color: #1d3b45; font-size: .95rem;}
.card p:last-child {margin-bottom: 0;}
.card ul {margin: 2px 0 9px 1.05rem; padding: 0; color: #1d3b45; font-size: .95rem; line-height: 1.9;}
.card li {margin-bottom: 7px;}

.meta {font-size: .76rem; color: #8aa6b0; margin: 0 0 8px 3px;}
.meta b {color: #0f6b7a; font-weight: 600;}

.chips {margin: 2px 0 4px;}
.chip {
  display: inline-block; padding: 3px 9px; margin: 0 6px 6px 0;
  border-radius: 6px; background: #eef7f9; border: 1px solid #dcecf0;
  font-size: .74rem; color: #3a6572;
}

.sect {font-size: .82rem; color: #6f8d98; margin: 18px 0 6px; letter-spacing: .5px;}

/* 折叠区：尽量轻，不抢主内容 */
div[data-testid="stExpander"] {border: none !important; box-shadow: none !important; margin-top: 2px;}
div[data-testid="stExpander"] details {
  border: 1px solid #f1f7f9 !important; border-radius: 9px !important;
  background: #fbfdfd !important; box-shadow: none !important;
}
div[data-testid="stExpander"] summary {
  font-size: .76rem !important; color: #9ab2ba !important;
  padding: 4px 11px !important; font-weight: 400 !important;
  background: transparent !important;
}
div[data-testid="stExpander"] summary:hover {color: #0f6b7a !important;}
div[data-testid="stExpander"] summary p {font-size: .76rem !important; color: inherit !important;}

.foot {margin-top: 34px; padding-top: 14px; border-top: 1px solid #eaf2f5;
  font-size: .74rem; color: #93aab3; text-align: center; line-height: 1.8;}

/* 消息气泡：只用于用户提问 */
div[data-testid="stChatMessage"] {
  background: transparent; padding: 0; margin-bottom: 4px;
}

/* 按钮 */
div[data-testid="stBaseButton-primary"] {
  background: #0f6b7a !important; border: none !important; border-radius: 10px !important;
  box-shadow: 0 4px 12px rgba(15, 107, 122, .2) !important;
}
div[data-testid="stBaseButton-primary"]:hover {background: #0c5561 !important;}
div[data-testid="stBaseButton-secondary"] {
  border-radius: 999px !important; border: 1px solid #dbeaf1 !important;
  background: #fff !important; color: #2f5c69 !important; font-size: .82rem !important;
}
div[data-testid="stBaseButton-secondary"]:hover {border-color: #0f6b7a !important; color: #0f6b7a !important;}

/* 输入框 */
div[data-testid="stChatInput"] {border-radius: 14px;}
div[data-testid="stChatInput"] textarea {font-size: .93rem;}

/* 手机适配 */
@media (max-width: 640px) {
  .block-container {padding-left: 14px !important; padding-right: 14px !important; padding-top: .9rem !important;}
  .hero {padding: 2px 0 12px; margin-bottom: 14px; gap: 9px;}
  .hero h1 {font-size: 1.12rem;}
  .hero .logo {width: 30px; height: 30px; border-radius: 9px; font-size: .92rem;}
  .hero .mark {display: none;}
  .welcome {padding: 20px 0 4px;}
  .welcome .big {font-size: 1rem;}
  .welcome .sub {font-size: .78rem;}
  .card {padding: 14px 15px; border-radius: 12px;}
  .card p, .card ul {font-size: .93rem; line-height: 1.85;}
  .card ul {margin-left: .9rem;}
  /* 示例问题一行两个 */
  div[data-testid="stHorizontalBlock"] {flex-wrap: wrap !important; gap: .5rem !important;}
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    flex: 1 1 44% !important; min-width: 44% !important;
  }
  div[data-testid="stBaseButton-secondary"] {
    font-size: .8rem !important; padding: .38rem .3rem !important;
    white-space: normal !important; line-height: 1.35 !important;
    height: auto !important; min-height: 2.4rem !important;
  }
  div[data-testid="stBaseButton-secondary"] p,
  div[data-testid="stBaseButton-secondary"] div[data-testid="stMarkdownContainer"] {
    white-space: normal !important; overflow: visible !important;
    text-overflow: clip !important; font-size: .78rem !important; line-height: 1.35 !important;
  }
  /* Streamlit 默认把按钮文字省略成…，手机上要允许换行 */
  .stMarkdownEllipsis, .stMarkdownEllipsis p {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
    display: block !important;
  }
  /* iOS 输入框小于 16px 会自动放大页面 */
  div[data-testid="stChatInput"] textarea {font-size: 16px !important;}
  .foot {margin-top: 20px; font-size: .69rem;}
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

st.markdown(
    """
<div class="hero">
  <div class="logo">🦷</div>
  <h1>口腔健康科普问答</h1>
  <div class="spacer"></div>
  <div class="mark">RAG</div>
</div>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("⚙️ 检索设置")
    mode = st.radio("检索方式", ["hybrid", "vector", "bm25"],
                    format_func=lambda m: {"hybrid": "混合（向量 + 关键词）",
                                           "vector": "向量语义",
                                           "bm25": "关键词"}[m])
    top_k = st.slider("召回片段数", 3, 8, 5)
    with_org = st.checkbox("同时推荐就诊机构", value=True)
    st.divider()
    if st.button("清空对话", use_container_width=True):
        st.session_state.history = []
        st.rerun()
    st.divider()
    with st.expander("📱 手机扫码使用"):
        _url = PUBLIC_URL or lan_url()
        if _url:
            st.image(make_qr(_url), width=150)
            st.caption(_url)
            if PUBLIC_URL:
                st.caption("扫码直接在手机上打开，界面会自动适配手机屏幕。")
            else:
                st.caption("手机和电脑连同一个 Wi-Fi，扫码即可打开，界面会自动适配手机屏幕。")
        else:
            st.caption("暂时读不到访问地址。")
    st.caption(ORG["disclaimer"])

EXAMPLES = [
    "牙齿中间穿了个洞怎么办",
    "补牙后一咬就疼正常吗",
    "拔牙后多久能吃东西",
    "洗牙能把牙洗白吗",
]

if "history" not in st.session_state:
    st.session_state.history = []
# 每次打开页面算一次独立运行：会话内只追加、不覆盖；关闭页面即全部清空
if "run_no" not in st.session_state:
    st.session_state.run_no = 1
    # 云端服务器是 UTC，统一换算成北京时间显示
    st.session_state.opened_at = datetime.now(timezone(timedelta(hours=8))).strftime("%H:%M")


def to_html(text: str) -> str:
    """把回答的简单 markdown 转成受控 HTML，便于放进卡片"""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out, bullets = [], []
    for ln in lines:
        if ln.startswith(("- ", "• ")):
            bullets.append(html.escape(ln[2:].strip()))
            continue
        if bullets:
            out.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
            bullets = []
        ln = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(ln))
        out.append(f"<p>{ln}</p>")
    if bullets:
        out.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
    return "".join(out)


def clean_name(source: str) -> str:
    return re.sub(r"^[KOW]\d+_", "", source)


# 欢迎语只在首次打开时出现；示例问题常驻在输入框上方
picked = st.session_state.pop("pending_q", None)
if not st.session_state.history:
    st.markdown(
        '<div class="welcome"><div class="big">有问题直接问，不用懂专业词</div>'
        '<div class="sub">回答只依据已入库的科普资料，并附出处</div></div>',
        unsafe_allow_html=True,
    )
    st.write("")

prompt = st.chat_input("输入你的问题，例如：牙齿有个洞怎么办")
question = (prompt or picked or "").strip()

if question:
    st.session_state.history.append({"role": "user", "text": question})
    started = time.time()
    with st.spinner("正在检索资料并生成回答…"):
        result = answer(question, top_k=top_k, mode=mode, with_org=with_org)
    st.session_state.history.append({
        "role": "assistant",
        "result": result,
        "elapsed": time.time() - started,
        "mode": {"hybrid": "混合检索", "vector": "向量检索", "bm25": "关键词检索"}[mode],
    })

with st.sidebar:
    n_q = sum(1 for m in st.session_state.history if m["role"] == "user")
    st.caption(f"本次运行（{st.session_state.opened_at} 打开）· 已问 {n_q} 个问题")
    st.caption("本轮对话只存在当前页面，关闭后自动清空。")

for msg in st.session_state.history:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["text"])
        continue

    r = msg["result"]
    st.markdown(f'<div class="card">{to_html(r["answer"])}</div>', unsafe_allow_html=True)

    # 检索详情与机构都收进折叠区，主区只留回答本身
    if r["orgs"]:
        with st.expander(f"就近就诊机构 · {len(r['orgs'])} 家（仅供参考）"):
            df_org = pd.DataFrame(r["orgs"])
            keep = [c for c in ["机构名", "城市", "机构类型", "地址", "电话", "医保定点"] if c in df_org.columns]
            st.dataframe(
                df_org[keep], use_container_width=True, hide_index=True,
                column_config={
                    "机构名": st.column_config.TextColumn("机构名", width="medium"),
                    "城市": st.column_config.TextColumn("城市", width="small"),
                    "机构类型": st.column_config.TextColumn("机构类型", width="medium"),
                    "地址": st.column_config.TextColumn("地址", width="large"),
                    "电话": st.column_config.TextColumn("电话", width="small"),
                    "医保定点": st.column_config.TextColumn("医保", width="small"),
                },
            )
            st.caption(ORG["disclaimer"])

    if r["hits"] or r["sources"]:
        with st.expander(f"依据与检索详情 · {len(r['sources'])} 篇 / {len(r['hits'])} 段"):
            st.caption(f"{msg['mode']} · 召回 {len(r['hits'])} 段 · {msg['elapsed']:.1f} 秒 · 引用 {len(r['sources'])} 篇")
            if r["sources"]:
                chips = "".join(
                    '<span class="chip">' + html.escape(clean_name(s)) + "</span>"
                    for s in r["sources"]
                )
                st.markdown('<div class="chips">' + chips + "</div>", unsafe_allow_html=True)
            for i, h in enumerate(r["hits"], 1):
                st.markdown(f"**{i}. {clean_name(h['source'])}** ｜ 相关度 `{h['score']:.3f}`")
                st.caption(h["text"][:400])

_hint = "想换个问题，也可以点这里" if st.session_state.history else "试试这些问题"
st.markdown(f'<div class="sect">{_hint}</div>', unsafe_allow_html=True)
cols = st.columns(4)
for col, ex in zip(cols, EXAMPLES):
    if col.button(ex, use_container_width=True, key=f"ex_{ex}"):
        st.session_state.pending_q = ex
        st.rerun()