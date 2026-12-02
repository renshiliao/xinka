#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xinka_query.py — MCP 查询补口（C2·闭源运行时侧 2026-10-06）
补 xinka_mcp 只有制卡/校验/保鲜、缺检索与关联查询的缺口。
用法: python3 xinka_query.py search <关键词> [卡目录]   # 按名/结论搜卡
      python3 xinka_query.py neighbors <卡名> [卡目录]  # 关联链查询（A5 数据源）
      python3 xinka_query.py stats [卡目录]             # 信任状态汇总（D1 数据源）
默认卡目录 = ./物理（md 卡）或同级 ./twin/（JSON 孪生）。
"""
import json
import os
import re
import sys
from datetime import datetime

DEFAULT_MD = "./物理"
DEFAULT_JSON = "./twin"


def load_cards(card_dir):
    cards = []
    if card_dir.endswith("twin") or any(f.endswith(".json") for f in os.listdir(card_dir)):
        for f in sorted(os.listdir(card_dir)):
            if not f.endswith(".json"):
                continue
            c = json.load(open(os.path.join(card_dir, f), encoding="utf-8"))
            c["_file"] = f
            cards.append(c)
    else:
        for f in sorted(os.listdir(card_dir)):
            if not re.match(r"^\d{2}-.+\.md$", f):
                continue
            text = open(os.path.join(card_dir, f), encoding="utf-8").read()
            m = re.search(r"^# 信卡·(.+?)（(.+?)）", text, re.M)
            claim_m = re.search(r"## 结论提炼\s*\n1\.\s*\*\*(.+?)\*\*", text)
            links = re.search(r"## 关联（A5·随卡携带）\n(.+)", text)
            cards.append({
                "claim": claim_m.group(1) if claim_m else (m.group(1) if m else f),
                "position": (re.search(r"position=([a-z0-9\-/\.]+)", text) or [None, ""])[1] if re.search(r"position=([a-z0-9\-/\.]+)", text) else "",
                "_file": f,
                "_links": links.group(1) if links else "",
                "_title": m.group(1) if m else f,
            })
    return cards


def search(kw, card_dir):
    cards = load_cards(card_dir)
    hits = [c for c in cards if kw.lower() in json.dumps(c, ensure_ascii=False).lower()]
    print(f"检索「{kw}」→ {len(hits)}/{len(cards)} 命中")
    for c in hits:
        print(f"  {c['_file']}: {str(c.get('claim', ''))[:60]}")
    return hits


def neighbors(name, card_dir):
    cards = load_cards(card_dir)
    for c in cards:
        if name in c["_file"] or name in str(c.get("_title", "")) or name in str(c.get("claim", "")):
            print(f"主卡: {c['_file']}")
            links = c.get("_links", "")
            if links:
                print(f"关联: {links}")
            else:
                print("关联: （JSON 孪生见 twin/ 对应卡 evidence/position）")
            return
    print(f"未找到: {name}")


def parse_when(v):
    """RFC 3339 → aware datetime（Z 与 ±HH:MM 归一成时间再比）；解析失败返回 None。
    语法兼容 Python 3.8（fromisoformat 不吃 Z 字面量，先归一）。"""
    if not isinstance(v, str):
        return None
    s = v.strip()
    if s.endswith(("Z", "z")):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else None


def stats(card_dir):
    cards = load_cards(card_dir)
    # 口径修正 2026-10-06：已验证=trust_level 精确匹配（关联≠验证，防虚高）
    ver = sum(1 for c in cards if c.get("trust_level") == "verified")
    pend = sum(1 for c in cards if c.get("trust_level") == "pending")
    print(f"卡总数 {len(cards)} · 已验证 {ver} · 待核验 {pend}")
    # X8 修刺 2026-12-03：到期序=时间序不是字符串序（Z 与 ±HH:MM 混排归一后比时间）；
    # 逐卡处理——缺字段/解析失败的卡显式「不采」并注明，不整体吞。
    dated, skipped = [], []
    for c in cards:
        fu = c.get("freshness_until")
        if not fu:
            skipped.append((c.get("_file", ""), "缺字段"))
            continue
        t = parse_when(fu)
        if t is None:
            skipped.append((c.get("_file", ""), "解析失败: %r" % fu))
            continue
        dated.append((t, c.get("_file", ""), fu))
    if dated:
        dated.sort(key=lambda r: r[0])
        t, fn, fu = dated[0]
        print(f"最近到期: {fn} @ {fu}（按时间序·Z/±HH:MM 归一）")
    for fn, why in skipped:
        print(f"  · 不采: {fn}（{why}）")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] not in ("search", "neighbors", "stats"):
        print(__doc__)
        sys.exit(1)
    cmd = args[0]
    try:
        if cmd == "search":
            search(args[1], args[2] if len(args) > 2 else DEFAULT_MD)
        elif cmd == "neighbors":
            neighbors(args[1], args[2] if len(args) > 2 else DEFAULT_MD)
        else:
            stats(args[1] if len(args) > 1 else DEFAULT_JSON)
    except BrokenPipeError:
        import os
        os._exit(0)  # 管道下游早关（如 | head）不算错
