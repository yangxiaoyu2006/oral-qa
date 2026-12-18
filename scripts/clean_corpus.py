# -*- coding: utf-8 -*-
"""清理语料：删掉活动/海报类无效文章，按标题重新归分区"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"

NOISE_WORDS = ("参加", "走进", "嘉年华", "启动仪式", "公益活动", "义诊", "科普小视频",
               "宣传海报", "宣传短视频", "宣传页", "活动总结", "宣传纪念活动",
               "行动宣言", "图书入选", "巡展", "宣讲团", "活动手册", "分享素材",
               "核心信息卡", "主题宣传", "活动方案", "活动通知",
               # 学会动态、会议、直播、榜单类
               "学会", "科协", "专委会", "分会", "榜单", "排名", "荣获", "获评",
               "称号", "入选", "战略合作", "签约", "合作", "直播", "节目", "访谈",
               "预告", "播出", "举办", "开展", "活动", "宣传", "报道", "发布",
               "征集", "演讲", "大赛", "竞赛", "基地", "单位", "年度", "会议",
               "短视频", "资源下载", "卡片集", "手册", "名单", "公示", "通知")
# 命中上述词但含以下关键词的，视为科普正文，保留
KEEP_WORDS = ("专家解读", "专家解密", "注意事项", "怎么办", "如何", "为什么",
              "误区", "预防", "治疗", "护理", "矫正", "种植", "补牙", "根管")

# 按顺序匹配，命中即归类；“儿童口腔”放最后，避免“孩子”类标题被误吞
TOPIC_RULES = [
    ("龋病与补牙", ("龋", "蛀牙", "补牙", "充填", "牙洞", "虫牙")),
    ("根管治疗", ("根管", "牙髓", "根尖")),
    ("牙周治疗", ("牙周", "牙龈", "洗牙", "洁治", "牙石", "刮治")),
    ("拔牙与智齿", ("拔牙", "智齿", "阻生", "干槽")),
    ("修复与种植", ("种植", "义齿", "镶牙", "牙冠", "烤瓷", "全瓷", "嵌体", "假牙")),
    ("正畸与矫正", ("正畸", "矫正", "牙套", "矫治", "不齐", "地包天", "错颌")),
    ("牙外伤", ("外伤", "磕", "折断", "脱落", "撞")),
    ("孕产妇口腔", ("孕", "妊娠", "哺乳")),
    ("口腔黏膜与全身", ("黏膜", "口腔癌", "口臭", "溃疡", "扁平苔藓", "唇腭裂", "全身")),
    ("牙齿美白与美观", ("美白", "氟斑牙", "四环素", "贴面", "美观", "笑容", "颜色")),
    ("儿童口腔", ("儿童", "宝宝", "乳牙", "窝沟", "婴幼儿", "青少年")),
]
STAGE_RULES = [
    ("术后维护", ("术后", "修复后", "维护", "复查", "复诊", "长期")),
    ("术前评估", ("预防", "保健", "检查", "刷牙", "牙膏", "牙线", "饮食", "习惯", "糖")),
]


def classify(title: str) -> tuple[str, str]:
    topic = "口腔科普"
    for name, kws in TOPIC_RULES:
        if any(k in title for k in kws):
            topic = name
            break
    stage = "治疗"
    for name, kws in STAGE_RULES:
        if any(k in title for k in kws):
            stage = name
            break
    return topic, stage


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    kept, removed = [], 0
    for r in rows:
        name, title = r[0], r[1]
        seed = not name.startswith(("K", "E", "W", "M"))  # 原始 7 篇政策/WHO 语料不参与清洗
        if (not seed) and any(w in title for w in NOISE_WORDS) and not any(k in title for k in KEEP_WORDS):
            path = OUT_DIR / name
            if path.exists():
                path.unlink()
            print(f"[删除] {title[:40]}")
            removed += 1
            continue
        if r[3] in ("预防保健", "诊疗修复", "就诊指引", "机构信息"):  # 已归好类的保持原分区
            kept.append(r)
            continue
        topic, stage = classify(title)
        r[3], r[4], r[5] = topic, topic, stage
        kept.append(r)

    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "标题", "来源URL", "分区", "主题", "治疗阶段", "可信等级", "字数", "采集日期"])
        w.writerows(kept)

    import collections
    c = collections.Counter(r[3] for r in kept)
    print(f"\n删除 {removed} 篇；剩余 {len(kept)} 篇，{sum(int(r[7]) for r in kept)} 字")
    for k, v in c.most_common():
        print(f"  {k:14s}{v}")


if __name__ == "__main__":
    main()
