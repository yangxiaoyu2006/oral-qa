# -*- coding: utf-8 -*-
"""生成回答：检索片段 → 提示词约束 → qwen-plus → 答案 + 来源 + 机构推荐"""
from __future__ import annotations

import re

import pandas as pd
from openai import OpenAI

from app.config import (
    DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM, MILVUS, ORG, SAFETY,
)
from app.retriever import retrieve

SYSTEM = (
    "你是口腔健康科普助手，读者是完全不懂牙科的普通人。只能依据【资料】回答，"
    "不得使用资料以外的知识，不得编造药名、剂量、价格、医院或医生信息。\n"
    "写作要求：\n"
    "1) 短：正文 110～170 字，30 秒内读完。一整段话说完，最多分成两段；不复述资料原文，不铺垫背景，不写总结段。\n"
    "2) 不要罗列：绝对不许分点、不许换行列条、不许用“- ”“1.”“第一、第二”“首先其次”。"
    "要把几个要点当成一个人顺嘴讲下来，用“而且”“还有”“所以”“要是”这种词串起来，"
    "句子之间有前后关系，不像在念条目。\n"
    "3) 口语：像跟朋友面对面说话。用“你”称呼对方；多用短句；"
    "少用“应”“需”“因此”“从而”“此外”“建议及时就诊”这类书面腔，改成“要”“得”“所以”“还有”“早点去看”。\n"
    "4) 说人话：能不用专业词就不用；必须用时，括号里写“会怎么做、有什么感觉”这种人能懂的话，"
    "不要用另一个术语去解释术语。示例：“刮治（把牙龈下面看不见的结石刮干净）”。"
    "不写“大白话：”“通俗地说”这类提示语，一个答案最多解释一个词。\n"
    "5) 开头就回答：只有“要不要／能不能／是不是／怎么办／多久／吃什么”这类能一句话给答案的问题，"
    "才把结论单独放第一行，一句话、不超过 15 个字，比如“能补，别拖。”“一咬就疼不正常，但别慌。”“能长回来，别扔。”，"
    "然后换行，接一整段连贯的话讲原因和要注意的事。"
    "解释型的（“为什么会疼”“是怎么回事”“牙龈为什么出血”这种），不用单独起一行，直接从一段话讲起，"
    "开头也别先写一句概括垫着，更别写“这得看情况”这种空话凑行数。\n"
    "6) 时间、次数、费用等数字照抄资料；资料没有的数字不写。\n"
    "7) 只有当对方确实在问费用、时间、去哪家医院，而资料又没写时，才在末尾补一句 10 字以内的实话，"
    "如“多少钱得问医院”；问的是别的事就完全不写，宁可空着。\n"
    "8) 遇到剧痛、脸肿、发烧、牙外伤、出血不止，直接说“别拖，尽快去口腔科”。\n"
    "9) 不做诊断、不开药、不写参考文献编号、不用 Markdown 标题。\n"
    "10) 结尾固定写一句：以上是科普，具体还得面诊确认。\n"
    "11) 轻松但不油：不玩梗、不用网络流行语、不夸张，别卖萌。\n"
    "语气示例（只学语气，不要照抄内容）：\n"
    "“能补，别拖。\n"
    "洞不会自己长好，越拖越深，真烂到牙神经就得做根管，那可比补牙麻烦多了。"
    "补之前医生一般会看看咬合，不然材料补高了一点，你回去一咬就硌得疼。"
    "补完当天先别用这边啃硬的，过两天没不舒服就正常用了。”"
)


def _client() -> OpenAI:
    return OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)


def _format_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        blocks.append(f"【资料{i}】{h['source']}\n{h['text']}")
    return "\n\n".join(blocks)


def recommend_orgs(question: str, top_n: int = 5) -> list[dict]:
    try:
        df = pd.read_csv(ORG["file"], encoding="utf-8-sig")
    except Exception:  # noqa: BLE001
        return []
    city = next((c for c in ["武汉", "北京", "上海", "广州", "深圳", "成都", "西安", "长沙"]
                 if c in question), "")
    if city:
        df = df[df["城市"].fillna("").str.contains(city)]
    if df.empty:
        return []
    if "医保定点" in df.columns:
        df = df.sort_values(by="医保定点", ascending=False)
    cols = [c for c in ["机构名", "城市", "行政区", "机构类型", "地址", "电话", "预约方式"] if c in df.columns]
    return df.head(top_n)[cols].to_dict("records")


def answer(question: str, top_k: int = 5, mode: str = "hybrid", with_org: bool = True) -> dict:
    hits = retrieve(question, top_k=top_k, mode=mode)

    if not hits:
        return {"answer": "现有资料里没有检索到相关内容，建议直接到口腔科就诊咨询。",
                "sources": [], "hits": [], "orgs": []}

    # 语义模式下用相似度兜底，避免答非所问
    if mode == "vector" and hits[0]["score"] < float(MILVUS["score_threshold"]):
        return {"answer": "现有资料未覆盖这个问题，建议到口腔科面诊确认。",
                "sources": [], "hits": hits, "orgs": []}

    resp = _client().chat.completions.create(
        model=LLM["model"],
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"【资料】\n{_format_context(hits)}\n\n【问题】{question}"},
        ],
        temperature=LLM["temperature"],
        max_tokens=LLM["max_tokens"],
        timeout=LLM["timeout"],
    )
    text = (resp.choices[0].message.content or "").strip()
    # 清掉模型自带的资料编号标记，避免出现“根据【，”这类半截引用
    text = re.sub(r"[（(【]?\s*资料\s*\d+\s*(第?\s*\d+\s*[条点]?)?[^）)】\n]{0,8}[）)】]", "", text)
    text = re.sub(r"资料\s*\d+", "", text)
    text = re.sub(r"根据\s*[，,、]\s*", "", text)
    text = re.sub(r"（\s*）|【\s*】", "", text)

    sources = sorted({h["source"] for h in hits})
    return {
        "answer": text,
        "sources": sources,
        "hits": hits,
        "orgs": recommend_orgs(question) if with_org else [],
    }
