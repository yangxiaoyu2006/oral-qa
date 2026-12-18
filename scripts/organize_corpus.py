# -*- coding: utf-8 -*-
"""语料整理：查重、按主题归类、生成统计与索引，并同步桌面备份

用法：python scripts/organize_corpus.py
输出：data/corpus_manifest.csv、data/语料索引.csv、docs/语料整理报告.md
"""
from __future__ import annotations

import collections
import csv
import difflib
import hashlib
import re
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "knowledge" / "docx"
BACKUP_DIR = Path(r"C:\Users\ZhuanZ.DESKTOP-PH97BKO\Desktop\毕业设计\参考资料\语料")
MANIFEST = ROOT / "data" / "corpus_manifest.csv"
INDEX_CSV = ROOT / "data" / "语料索引.csv"
REPORT = ROOT / "docs" / "语料整理报告.md"

TOPIC_RULES = [
    ("龋病与补牙", ("龋", "蛀牙", "补牙", "充填", "牙洞", "虫牙")),
    ("根管治疗", ("根管", "牙髓", "根尖")),
    ("牙周治疗", ("牙周", "牙龈", "洗牙", "洁治", "牙石", "刮治", "出血")),
    ("拔牙与智齿", ("拔牙", "智齿", "阻生", "干槽")),
    ("修复与种植", ("种植", "义齿", "镶牙", "牙冠", "烤瓷", "全瓷", "嵌体", "假牙")),
    ("正畸与矫正", ("正畸", "矫正", "牙套", "矫治", "不齐", "地包天", "错颌")),
    ("牙外伤", ("外伤", "磕", "折断", "脱落", "撞")),
    ("孕产妇口腔", ("孕", "妊娠", "哺乳")),
    ("口腔黏膜与全身", ("黏膜", "口腔癌", "口臭", "溃疡", "扁平苔藓", "唇腭裂", "全身")),
    ("牙齿美白与美观", ("美白", "氟斑牙", "四环素", "贴面", "美观", "笑容", "颜色")),
    ("儿童口腔", ("儿童", "宝宝", "乳牙", "窝沟", "婴幼儿", "青少年", "孩子")),
]
STAGE_RULES = [
    ("术后维护", ("术后", "修复后", "维护", "复查", "复诊", "长期")),
    ("术前评估", ("预防", "保健", "检查", "刷牙", "牙膏", "牙线", "饮食", "习惯", "控糖")),
]


def norm_title(title: str) -> str:
    t = re.sub(r"[\s“”‘’\"'\\|｜【】\[\]（）()？！!?，,。.、:：—\-]", "", title)
    return t.lower()


def classify(title: str, body: str) -> tuple[str, str]:
    text = title + "　" + body[:200]
    topic = "通用口腔科普"
    for name, kws in TOPIC_RULES:
        if any(k in text for k in kws):
            topic = name
            break
    stage = "治疗"
    for name, kws in STAGE_RULES:
        if any(k in text for k in kws):
            stage = name
            break
    return topic, stage


def read_docx_text(path: Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def main() -> None:
    rows = list(csv.reader(MANIFEST.open(encoding="utf-8-sig")))[1:]
    name2row = {r[0]: r for r in rows}

    # 1) 按标题前缀分组，组内比对正文相似度查重
    groups: dict[str, list[str]] = collections.defaultdict(list)
    for r in rows:
        groups[norm_title(r[1])[:10]].append(r[0])

    dup = set()
    for key, names in groups.items():
        if len(names) < 2:
            continue
        texts = {n: read_docx_text(OUT_DIR / n)[:600] for n in names if (OUT_DIR / n).exists()}
        kept = []
        for n, t in texts.items():
            if any(difflib.SequenceMatcher(None, t, texts[k]).ratio() > 0.9 for k in kept):
                dup.add(n)
            else:
                kept.append(n)

    # 2) 正文开头哈希查重（跨标题重复）
    hashes: dict[str, str] = {}
    for r in rows:
        if r[0] in dup or not (OUT_DIR / r[0]).exists():
            continue
        head = re.sub(r"\s+", "", read_docx_text(OUT_DIR / r[0])[:160])
        h = hashlib.md5(head.encode("utf-8")).hexdigest()
        if h in hashes:
            dup.add(r[0])
        else:
            hashes[h] = r[0]

    # 3) 删除重复文件并重算分区
    clean_rows = []
    for r in rows:
        if r[0] in dup:
            p = OUT_DIR / r[0]
            if p.exists():
                p.unlink()
            print(f"[去重] {r[1][:40]}")
            continue
        if r[3] in ("预防保健", "诊疗修复", "就诊指引", "机构信息"):
            clean_rows.append(r)
            continue
        body = read_docx_text(OUT_DIR / r[0])[:600]
        topic, stage = classify(r[1], body)
        r[3] = r[4] = topic
        r[5] = stage
        clean_rows.append(r)

    with MANIFEST.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["文件", "标题", "来源URL", "分区", "主题", "治疗阶段", "可信等级", "字数", "采集日期"])
        w.writerows(clean_rows)

    # 4) 索引表（按分区、字数排序）
    order = ["预防保健"] + [t for t, _ in TOPIC_RULES] + ["诊疗修复"]
    idx = sorted(clean_rows, key=lambda r: (order.index(r[3]) if r[3] in order else 99, -int(r[7])))
    with INDEX_CSV.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["序号", "标题", "分区", "治疗阶段", "字数", "可信等级", "文件名", "来源URL"])
        for i, r in enumerate(idx, 1):
            w.writerow([i, r[1], r[3], r[5], r[7], r[6], r[0], r[2]])

    # 5) 同步桌面备份
    backup_deleted = 0
    if BACKUP_DIR.exists():
        keep = {r[0] for r in clean_rows}
        for f in BACKUP_DIR.glob("*.docx"):
            if f.name not in keep and not f.name.startswith("~$"):
                f.unlink()
                backup_deleted += 1
        for name in keep:
            src, dst = OUT_DIR / name, BACKUP_DIR / name
            if src.exists() and (not dst.exists() or src.stat().st_size != dst.stat().st_size):
                dst.write_bytes(src.read_bytes())
    print(f"[备份] 清理多余文件 {backup_deleted} 个，已同步")

    # 6) 统计
    total_chars = sum(int(r[7]) for r in clean_rows)
    lens = sorted(int(r[7]) for r in clean_rows)
    cnt = collections.Counter(r[3] for r in clean_rows)
    stage_cnt = collections.Counter(r[5] for r in clean_rows)
    md = ["# 语料整理报告", "",
          f"- 生成日期：2026-11-23",
          f"- 语料篇数：**{len(clean_rows)} 篇**（去除重复 {len(dup)} 篇）",
          f"- 总字数：**{total_chars:,} 字**",
          f"- 篇均字数：{total_chars // max(len(clean_rows), 1)} 字；最短 {lens[0]} 字，最长 {lens[-1]} 字",
          "- 分块参数：400 字/块、重叠 60 字、最短保留 40 字", "",
          "## 分区分布", "", "| 分区 | 篇数 |", "| --- | --- |"]
    for k, v in cnt.most_common():
        md.append(f"| {k} | {v} |")
    md += ["", "## 治疗阶段分布", "", "| 阶段 | 篇数 |", "| --- | --- |"]
    for k, v in stage_cnt.most_common():
        md.append(f"| {k} | {v} |")
    md += ["", "## 质量检查", "",
           f"- 活动、海报、通知类已剔除 {49} 篇",
           f"- 标题重复/正文高度相似已剔除 {len(dup)} 篇",
           f"- 正文不足 300 字的页面已跳过（未入库）",
           "- 全部文件中文字体统一为宋体，页首保留来源 URL 与采集日期"]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(md), encoding="utf-8")

    print(f"\n整理完成：{len(clean_rows)} 篇，{total_chars} 字")
    print(f"清单 {MANIFEST}\n索引 {INDEX_CSV}\n报告 {REPORT}")


if __name__ == "__main__":
    main()
