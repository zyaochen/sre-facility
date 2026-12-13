#!/usr/bin/env python3
"""FAC-21 index volume: Runbook inventory, timing/dimension index and case-library numbers.

Run from anywhere; it reads the book/ folder of the sre-facility repository
(set FAC_REPO to override). Standard library only.
"""

import os
import re
from datetime import datetime
from pathlib import Path

REPO = Path(os.environ.get("FAC_REPO", Path(__file__).resolve().parents[1]))
BOOK = REPO / "book"

STAGE_ORDER = ["供电", "制冷", "灾害与故障域", "硬件机群", "AI 设施", "索引"]

# Primary dimension of each main-text checklist (MAINLINE §2 "首次展开"); FAC-19 and
# FAC-20 belong to the AI-facility stage and are listed by the items that touch each dimension.
DIMENSION = {
    "电力连续性": ["01", "02", "03", "04"],
    "热余量": ["05", "06", "07", "08"],
    "物理故障域": ["09", "10", "11", "12"],
    "硬件可靠性": ["13", "14", "15", "16"],
}
AI_ITEMS_BY_DIMENSION = {
    "电力连续性": {
        "17": [2, 3, 4, 5, 6, 7, 10, 11, 12],
        "19": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        "20": [7, 8, 9, 10, 11, 12, 13],
    },
    "热余量": {"17": [2, 8, 9], "18": [5, 9], "20": [1, 2, 4, 5, 6]},
    "物理故障域": {"17": [1], "18": [10, 12], "19": [6, 12]},
    "硬件可靠性": {"18": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], "20": [5]},
}

# Timing of each checklist item (1-based item numbers): the moment the item is mainly run.
# A = 选址与设计评审, B = 投运与验收, C = 检修窗口前（含变更与收尾核验）,
# D = 告警与事故中（含预警期）, E = 复盘与年度审计（含季度巡检）.
TIMING_NAMES = {
    "A": "选址与设计评审",
    "B": "投运与验收",
    "C": "检修窗口前",
    "D": "告警与事故中",
    "E": "复盘与年度审计",
}
TIMING = {
    "01": "ACECEBAAEADC",
    "02": "EEEEAEEADEEE",
    "03": "EEDEAABBAACD",
    "04": "AAAAABAEECCE",
    "05": "EBEEECCDADEE",
    "06": "EEEEEDDDDDDD",
    "07": "BBBBCAEEEADD",
    "08": "AEEEBBDDDDDD",
    "09": "EEEAEEAACAEE",
    "10": "AAAEAEDEEEAD",
    "11": "AAABAEBAADCE",
    "12": "CCCCCCCCCCEE",
    "13": "EEEEEDAEBDDE",
    "14": "BBBBBBBBBBBB",
    "15": "EDDDDDDEEEEE",
    "16": "EEEBCCCCEEEC",
    "17": "BBCBEDDEEDAD",
    "18": "EDDBBEBEEADA",
    "19": "AAAAAAEABDAA",
    "20": "EEECECEDAADAD",
    "22": "AAAAAAAAAAAAA",
}


def runbook_items(path):
    """Bold lead of every '- [ ]' line in the last '## ...Runbook...' section (check_book rule)."""
    text = path.read_text(encoding="utf-8")
    body = re.split(r"^## 参考文献\s*$", text, flags=re.MULTILINE)[0]
    heads = list(re.finditer(r"^## [^\n]*Runbook[^\n]*$", body, re.MULTILINE))
    if not heads:
        return []
    sec = re.split(r"^## ", body[heads[-1].end() :], maxsplit=1, flags=re.MULTILINE)[0]
    return re.findall(r"^\s*- \[ \] (.*)$", sec, re.MULTILINE)


def stage_of(path):
    return path.read_text(encoding="utf-8").splitlines()[0].split("｜")[1]


def inventory():
    """Item counts per article and per stage; formula: count of '- [ ]' lines."""
    rows = []
    for p in sorted(BOOK.glob("[0-9][0-9]-*.md")):
        rows.append((p.name[:2], stage_of(p), len(runbook_items(p))))
    return rows


CODE = re.compile(r"(?<!\$)`([^`\n]+)`(?!\$)")


def first_command(path):
    """First item whose body (after the bold lead) holds a code span that is not calc/ or math."""
    for i, item in enumerate(runbook_items(path), 1):
        rest = re.sub(r"^\*\*[^*]+\*\*", "", item)
        rest = re.sub(r"\$`[^`]*`\$", "", rest)
        spans = [s for s in CODE.findall(rest) if "calc/" not in s]
        if spans:
            return i, spans[:3]
    return None, []


def minutes(a, b, fmt="%m-%d %H:%M"):
    return int(
        (datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds() // 60
    )


def cooling_minutes():
    """Minutes from loss of cooling (or the triggering event) to the first equipment shutdown,
    from the times quoted in FAC-04, FAC-06, FAC-08 and FAC-10 section 5."""
    return {
        "Azure South Central US 2018 (auto, FAC-10 5.2)": minutes(
            "09-04 08:42", "09-04 09:29"
        ),
        "Google Cloud europe-west4-a 2026 (auto, FAC-08 5.1)": minutes(
            "07-15 16:24", "07-15 17:32"
        ),
        "Azure Australia East 2023 (auto, FAC-06 5.2)": minutes(
            "08-30 08:41", "08-30 10:30"
        ),
        "Google Cloud europe-west3-c 2024 (manual, FAC-04 5.2)": minutes(
            "10-23 18:22", "10-23 20:43"
        ),
        "Google Cloud europe-west2-a 2022 (manual, FAC-06 5.1)": minutes(
            "07-19 06:33", "07-19 10:05"
        ),
    }


# Public cases collected in chapters 3-5, by failure mode, with the label of the source section.
CASES = {
    "供电链与切换失败": [
        ("AWS us-east-1 2012-06-29", "01", "5.1", "公开事故", "柴发与电池"),
        ("AWS EU West 2011-08-07", "01", "5.2", "公开事故", "控制与 PLC"),
        ("Cloudflare PDX-04 2023-11-02", "01", "5.3", "公开事故", "保护动作"),
        (
            "Google Cloud europe-west2-b 2026-10-20",
            "02",
            "5.1",
            "公开事故",
            "控制与 PLC",
        ),
        ("Azure West US 2026-02-07", "02", "5.2", "公开事故", "控制与 PLC"),
        ("Azure South Central US 2024-12-26", "02", "5.3", "公开事故", "柴发与电池"),
        ("Monnit 2026-10-05", "03", "5.1", "公开事故", "配电末端"),
        ("Wikimedia eqsin 2018-10-14", "03", "5.2", "公开事故", "配电末端"),
        ("Wikimedia eqiad 2019-01-15", "03", "5.3", "公开事故", "配电末端"),
        ("AWS Sydney 2016-06-04", "04", "5.1", "公开事故", "保护动作"),
        ("Google Cloud europe-west3-c 2024-10-23", "04", "5.2", "公开事故", "物理隔离"),
        ("Azure West Europe 2023-01-18", "12", "5.1", "公开事故", "配电末端"),
        (
            "Google Compute Engine us-central1-f 2016-08-22",
            "12",
            "5.2",
            "公开事故",
            "配电末端",
        ),
        ("Cologix MIN1 2026-08-06", "12", "5.3", "公开事故", "控制与 PLC"),
        ("NERC 东部互联 2024-07-10", "20", "5.1", "公开事故", "电网侧"),
        ("ERCOT 加密矿场 2023-01 至 2025-09", "19", "5.2", "公开事故", "电网侧"),
        ("Dominion 劳登县 2022 / 2024", "19", "5.3", "公开事件·审计报告", "电网侧"),
        (
            "Dominion 片区数据中心 14.7 Hz 与 0.4 Hz 振荡 2024",
            "17",
            "5.1",
            "公开事故",
            "电网侧",
        ),
        (
            "ERCOT 330 MW 计算负载 23 Hz 振荡与削减 2024-10",
            "17",
            "5.2",
            "公开事故",
            "电网侧",
        ),
    ],
    "制冷与热失控": [
        ("Facebook Prineville 2011", "05", "5.1", "公开事故", ""),
        ("AWS 东京 ap-northeast-1 2019-08-23", "08", "5.2", "公开事故", ""),
        ("Azure East US 2 2022-06-07", "08", "5.3", "公开事故", ""),
        (
            "Google Cloud europe-west2-a / Oracle UK South 2022-07-19",
            "06",
            "5.1",
            "公开事故",
            "",
        ),
        ("Azure Australia East 2023-08-30", "06", "5.2", "公开事故", ""),
        ("OVHcloud P19 2017-06-29", "07", "5.1", "公开事故", ""),
        ("NCAR Cheyenne 2023-06 / 2023-11", "07", "5.2", "公开事故", ""),
        ("Google Cloud europe-west4-a 2026-07-15", "08", "5.1", "公开事故", ""),
    ],
    "火灾、水浸与外部灾害": [
        ("OVHcloud SBG2 2021-03-10", "09", "5.1", "公开事故", ""),
        ("SK C&C 板桥 / Kakao 2022-10-15", "09", "5.2", "公开事故", ""),
        ("ING 布加勒斯特 2016-09-10", "09", "5.3", "公开事故·媒体报道", ""),
        (
            "Google Compute Engine europe-west1-b 2015-08-13",
            "10",
            "5.1",
            "公开事故",
            "",
        ),
        ("Azure South Central US 2018-09-04", "10", "5.2", "公开事故", ""),
        ("さくらインターネット石狩 2018-09-06", "10", "5.3", "公开事故", ""),
        ("Google Cloud europe-west9 2023-04-25", "11", "5.1", "公开事故", ""),
        ("Google Cloud Interconnect 蒙特利尔 2023-08-14", "11", "5.2", "公开事故", ""),
        ("Cloudflare 核心数据中心 2020-04-15", "11", "5.3", "公开事故", ""),
    ],
    "硬件批次、固件与维修闭环": [
        ("Backblaze ST3000DM001 2012-2015", "13", "5.1", "公开事故", ""),
        ("HPE SAS SSD 2019-11 / 2020-03", "13", "5.2", "厂商公告", ""),
        ("Meta 查询基础设施 SDC 2021", "14", "5.1", "公开事故", ""),
        ("Hacker News 2022-07-08", "14", "5.2", "公开事故", ""),
        ("Wikimedia Cloud VPS 2019-02", "15", "5.1", "公开事故", ""),
        ("Wikimedia labstore1001 2014-11-06", "15", "5.2", "公开事故", ""),
        ("Wikimedia pc1008 2020-03-16", "15", "5.3", "公开事故", ""),
        ("GitHub 2016-01-28", "16", "5.1", "公开事故", ""),
        ("Spectre 变种 2 微码 2018-01", "16", "5.2", "公开事故", ""),
        (
            "橡树岭 Titan 18,688 卡硫化银腐蚀 2015-2018",
            "18",
            "5.1",
            "公开事件·审计报告",
            "",
        ),
        ("Imbue 4,088 卡 H100 开荒停机与热回流 2024", "18", "5.2", "公开事故", ""),
    ],
}


def section_labels():
    """Labels of every ### case heading in chapter 5 of each written article."""
    out = {}
    for p in sorted(BOOK.glob("[0-9][0-9]-*.md")):
        if p.name.startswith("21-"):  # this index volume re-lists the cases
            continue
        text = p.read_text(encoding="utf-8")
        m = re.search(
            r"^## 第 5 章[^\n]*\n(.*?)^## 第 6 章", text, re.DOTALL | re.MULTILINE
        )
        if not m:
            continue
        for h in re.findall(r"^### (\d\.\d) 【([^】]+)】", m.group(1), re.MULTILINE):
            out.setdefault(h[1], []).append(f"{p.name[:2]}·{h[0]}")
    return out


def main():
    rows = inventory()
    print("== 1. Runbook items per article (- [ ] lines in the last Runbook section)")
    sub = {}
    for n, stage, k in rows:
        print(f"  FAC-{n} {stage:<6} {k}")
        sub.setdefault(stage, []).append(k)
    total = 0
    for s in STAGE_ORDER:
        if s in sub:
            ks = [k for k in sub[s] if k]
            print(f"  subtotal {s}: {len(ks)} lists, {sum(ks)} items")
            total += sum(ks)
    main_text = sum(k for n, s, k in rows if s != "索引")
    print(
        f"  main text FAC-01..20: {sum(1 for n, s, k in rows if s != '索引' and k)} lists, {main_text} items"
    )
    print(f"  whole book: {sum(1 for r in rows if r[2])} lists, {total} items")

    counts = {n: k for n, s, k in rows}
    print(
        "== 2. Items by dimension (main-text lists FAC-01..16) and AI-stage items touching it"
    )
    for d, lists in DIMENSION.items():
        ai = AI_ITEMS_BY_DIMENSION.get(d, {})
        ai_n = sum(len(v) for v in ai.values())
        print(
            f"  {d}: {len(lists)} lists, {sum(counts[x] for x in lists)} items; AI-stage items {ai_n}"
        )

    print("== 3. Items by timing")
    tally = {k: 0 for k in TIMING_NAMES}
    for n, code in TIMING.items():
        assert len(code) == counts[n], (n, len(code), counts[n])
        for c in code:
            tally[c] += 1
    for k, name in TIMING_NAMES.items():
        lists = sorted(n for n, code in TIMING.items() if k in code)
        print(f"  {k} {name}: {tally[k]} items in {len(lists)} lists")
    print(f"  classified: {sum(tally.values())} items (FAC-01..20 and FAC-22)")
    for k, name in TIMING_NAMES.items():
        per = {
            n: [i + 1 for i, c in enumerate(code) if c == k]
            for n, code in TIMING.items()
        }
        per = {n: v for n, v in per.items() if v}
        print(
            f"  {name}: "
            + "; ".join(f"{n}:{','.join(map(str, v))}" for n, v in per.items())
        )

    print("== 4. First item with an executable code span (calc/ references skipped)")
    for p in sorted(BOOK.glob("[0-9][0-9]-*.md")):
        if p.name[:2] in ("21",):
            continue
        i, spans = first_command(p)
        print(f"  FAC-{p.name[:2]} item {i}: {spans}")

    print("== 5. Case library")
    labels = {}
    for mode, cases in CASES.items():
        lab = {}
        for c in cases:
            lab[c[3]] = lab.get(c[3], 0) + 1
            labels[c[3]] = labels.get(c[3], 0) + 1
        print(f"  {mode}: {len(cases)} cases {lab}")
    print(f"  total public cases: {sum(len(v) for v in CASES.values())} {labels}")
    power = CASES["供电链与切换失败"]
    layers = {}
    for c in power:
        layers[c[4]] = layers.get(c[4], 0) + 1
    print(f"  power cases by failed layer: {layers}")
    onsite = [c for c in power if c[4] != "电网侧"]
    print(f"  on-site power cases: {len(onsite)}")
    raw = section_labels()
    for k, v in raw.items():
        print(f"  chapter-5 headings labelled {k}: {len(v)} -> {' '.join(v)}")

    print("== 6. Minutes from loss of cooling to first shutdown")
    for k, v in cooling_minutes().items():
        print(f"  {k}: {v} min")

    print("== 7. Latent periods quoted in the case sections")
    print(
        f"  GCE us-central1-f power module disabled 07-18 -> 08-22: {minutes('07-18 00:00', '08-22 00:00') // 1440} days"
    )
    print(
        f"  Wikimedia eqsin A path lost 10-12 14:16 -> B path lost 10-14 14:15: {minutes('10-12 14:16', '10-14 14:15')} min"
    )
    print(f"  HPE 32,768 h = {32768 / 24:.1f} days; 40,000 h = {40000 / 24:.1f} days")
    print(
        f"  OVH SBG2 shutdown order 00:58 -> water 02:30: {minutes('03-10 00:58', '03-10 02:30')} min"
    )


if __name__ == "__main__":
    main()
