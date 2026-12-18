# -*- coding: utf-8 -*-
"""合并机构信息子库：院区数据 + 医保局名单，统一字段并校验"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORG = ROOT / "data" / "organizations.csv"
YBJ = ROOT / "data" / "organizations_ybj.csv"

HEADER = ["机构名", "城市", "行政区", "机构类型", "诊疗项目", "地址", "电话",
          "门诊时间", "预约方式", "官网", "医保定点", "采集日期", "来源"]


def main() -> None:
    rows: list[list[str]] = []

    if ORG.exists():
        old = list(csv.reader(ORG.open(encoding="utf-8-sig")))
        for r in old[1:]:
            if len(r) >= 10:
                rows.append([r[0], r[1], r[2], r[3], r[4], r[5], "", r[6], r[7], r[8],
                             "是", r[9], "武汉大学口腔医院官网"])

    bad = 0
    if YBJ.exists():
        data = list(csv.reader(YBJ.open(encoding="utf-8-sig")))
        for r in data[1:]:
            if len(r) != len(HEADER):
                bad += 1
                print(f"[字段数不符 {len(r)}] {r[:2]}")
                continue
            rows.append(r)
    print(f"待写入 {len(rows)} 条（字段异常 {bad} 条）")

    seen, uniq = set(), []
    for r in rows:
        key = (r[0], r[5])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)

    with ORG.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(uniq)

    districts = {}
    for r in uniq:
        districts[r[2]] = districts.get(r[2], 0) + 1
    print(f"机构库：{len(uniq)} 条")
    for k, v in sorted(districts.items(), key=lambda x: -x[1]):
        print(f"  {k or '未标'}：{v}")


if __name__ == "__main__":
    main()
