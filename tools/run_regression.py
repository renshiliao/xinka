#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_regression.py — Xinka 回归判官 + 口径等价锁（机器判红绿，人眼退役）

用法:
    python3 tools/run_regression.py              # 判官+等价锁一跑全过（README 一行命令）
    python3 tools/run_regression.py --judge      # 只跑回归判官
    python3 tools/run_regression.py --equiv      # 只跑口径等价锁

判官（X9 修刺 2026-12-03）：
  good 夹具 examples/good/*.json → xinka_check.py 零错误逐张过；
  bad 夹具 examples/bad/*.json  → 期望错误码集合与 examples/expected_errors.json
  逐张精确对上（多报/少报/漏报都红）；夹具清单与基准文件双向零差。
等价锁：tools/limits_canonical.json（口径单源）== xinka_check 常量/行为
  == schema JSON == docs 文本数字——四处对账，改一处不同步即红。
如实边界：锁形制口径（长度/枚举/码表）；语义判、引文逐字比对不在本锁内
  （那面走 xinka_evidence / reverify）。
零依赖（stdlib only）。语法兼容 Python 3.8。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECKER = os.path.join(HERE, "xinka_check.py")
CANON = os.path.join(HERE, "limits_canonical.json")
GOOD_DIR = os.path.join(ROOT, "examples", "good")
BAD_DIR = os.path.join(ROOT, "examples", "bad")
EXPECTED = os.path.join(ROOT, "examples", "expected_errors.json")
PY = sys.executable or "python3"


def _run_checker(path):
    r = subprocess.run([PY, CHECKER, path], capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _err_codes(out):
    return sorted(set(re.findall(r"ERROR\s+(R\d+)", out)))


def judge():
    """回归判官：good 全过、bad 逐张对上期望错误码。返回 (ok, 明细行列表)。"""
    lines, ok = [], True
    expected = json.load(open(EXPECTED, encoding="utf-8"))
    good = sorted(f for f in os.listdir(GOOD_DIR) if f.endswith(".json"))
    bad = sorted(f for f in os.listdir(BAD_DIR) if f.endswith(".json"))
    # 夹具清单与基准双向零差（基准文件是判官的唯一判据，缺漏即红）
    missing = [f for f in bad if f not in expected]
    extra = [f for f in expected if f not in bad]
    if missing or extra:
        ok = False
        lines.append("✗ expected_errors.json 与 bad 夹具不合：缺 %s 多 %s" % (missing, extra))
    for f in good:
        rc, out = _run_checker(os.path.join(GOOD_DIR, f))
        if rc != 0:
            ok = False
            lines.append("✗ good/%s 未过（应零错误）:\n%s" % (f, out.strip()[:400]))
        else:
            lines.append("✓ good/%s 过（零错误）" % f)
    for f in bad:
        if f not in expected:
            continue
        rc, out = _run_checker(os.path.join(BAD_DIR, f))
        want = sorted(set(expected[f]))
        got = _err_codes(out)
        if rc == 0:
            ok = False
            lines.append("✗ bad/%s 竟然通过（期望报 %s）" % (f, want))
        elif got != want:
            ok = False
            lines.append("✗ bad/%s 错误码不合：期望 %s 实得 %s" % (f, want, got))
        else:
            lines.append("✓ bad/%s 报 %s（与基准一致）" % (f, "/".join(got)))
    lines.append("判官: good %d/%d 过 · bad %d/%d 错误码对上"
                 % (len(good) - sum(1 for l in lines if l.startswith("✗ good")),
                    len(good),
                    len(bad) - sum(1 for l in lines if l.startswith("✗ bad")), len(bad)))
    return ok, lines


def equivalence():
    """口径等价锁：单源==xinka_check==schema==docs。返回 (ok, 明细行列表)。"""
    lines, ok = [], True

    def chk(name, cond, detail=""):
        nonlocal ok
        if cond:
            lines.append("✓ %s" % name)
        else:
            ok = False
            lines.append("✗ %s %s" % (name, detail))

    canon = json.load(open(CANON, encoding="utf-8"))
    lim = canon["limits"]
    enums = canon["enums"]
    rcodes = canon["r_codes"]
    s03 = json.load(open(os.path.join(ROOT, "schema", "xinka-0.3.schema.json"),
                         encoding="utf-8"))
    s10 = json.load(open(os.path.join(ROOT, "schema", "xinka-1.0.0.schema.json"),
                         encoding="utf-8"))
    doc1 = open(os.path.join(ROOT, "docs", "信卡标准-v1.0.0.md"), encoding="utf-8").read()
    sys.path.insert(0, HERE)
    import xinka_check

    # —— 上限三源对账 ——
    chk("claim 上限 单源==xinka_check==schema0.3",
        (lim["claim"]["min"], lim["claim"]["max"]) == xinka_check.LIMITS["claim"]
        == (s03["properties"]["claim"]["minLength"], s03["properties"]["claim"]["maxLength"]),
        "单源 %s 校验器 %s schema %s" % ((lim["claim"]["min"], lim["claim"]["max"]),
                                   xinka_check.LIMITS["claim"],
                                   (s03["properties"]["claim"]["minLength"],
                                    s03["properties"]["claim"]["maxLength"])))
    chk("quote 上限 单源==xinka_check==schema0.3",
        (lim["quote"]["min"], lim["quote"]["max"]) == xinka_check.LIMITS["quote"]
        == (s03["properties"]["evidence"]["items"]["properties"]["quote"]["minLength"],
            s03["properties"]["evidence"]["items"]["properties"]["quote"]["maxLength"]),
        "单源 %s 校验器 %s" % ((lim["quote"]["min"], lim["quote"]["max"]), xinka_check.LIMITS["quote"]))
    chk("position 上限 单源==xinka_check==schema0.3",
        (lim["position"]["min"], lim["position"]["max"]) == xinka_check.LIMITS["position"]
        and s03["properties"]["position"]["maxLength"] == lim["position"]["max"],
        "单源 %s 校验器 %s schema max %s" % ((lim["position"]["min"], lim["position"]["max"]),
                                       xinka_check.LIMITS["position"],
                                       s03["properties"]["position"]["maxLength"]))
    # 标签值 400：单源 == schema1.0 == docs 文本数字（grep 级）
    t400 = s10["properties"]["标签集"]["items"]["properties"]["值"]["maxLength"]
    m400 = re.search(r"非空、≤(\d+) 字符", doc1)
    chk("标签值上限 单源==schema1.0==docs「非空、≤N 字符」",
        m400 is not None and lim["标签值"]["max"] == t400 == int(m400.group(1)),
        "单源 %s schema %s docs %s" % (lim["标签值"]["max"], t400,
                                 m400.group(1) if m400 else None))

    # —— 枚举三源对账 ——
    chk("trust_level 枚举 单源==schema0.3==校验器行为",
        enums["trust_level_v0x"] == s03["properties"]["trust_level"]["enum"]
        and _enum_behavior(xinka_check, "trust_level", enums["trust_level_v0x"], "R3"),
        "单源 %s schema %s" % (enums["trust_level_v0x"], s03["properties"]["trust_level"]["enum"]))
    tier_enum = s03["properties"]["verification"]["properties"]["sources"][
        "items"]["oneOf"][1]["properties"]["tier"]["enum"]
    chk("source_tier 枚举 单源==schema0.3==校验器行为",
        enums["source_tier_v0x"] == tier_enum
        and _tier_behavior(xinka_check, enums["source_tier_v0x"]),
        "单源 %s schema %s" % (enums["source_tier_v0x"], tier_enum))
    chk("card_type(v0.3) 枚举 单源==schema0.3==xinka_check",
        enums["card_type_v03"] == s03["properties"]["card_type"]["enum"]
        == list(xinka_check.CARD_TYPES),
        "单源 %s 校验器 %s" % (enums["card_type_v03"], xinka_check.CARD_TYPES))
    chk("card_type(v1 六卡类) 枚举 单源==schema1.0==docs",
        enums["card_type_v1"] == s10["properties"]["card_type"]["enum"]
        and all(("`%s`" % c) in doc1 or (c in doc1) for c in enums["card_type_v1"]),
        "单源 %s schema %s" % (enums["card_type_v1"], s10["properties"]["card_type"]["enum"]))
    chk("来源档(亲验|转述|待验) 枚举 单源==schema1.0==docs",
        enums["来源档_v1"] == s10["properties"]["标签集"]["items"][
            "properties"]["验证"]["properties"]["来源档"]["enum"]
        and all(c in doc1 for c in enums["来源档_v1"]),
        "")
    chk("维度 枚举 单源==schema1.0",
        enums["维度_v1"] == s10["properties"]["标签集"]["items"]["properties"]["维度"]["enum"],
        "")

    # —— R 码表 ——
    chk("R 码表(v0.x R1-R12) 单源==校验器在场==基准文件码全在表内",
        _codes_in_checker(xinka_check_src(), rcodes["v0x"])
        and _expected_codes_in(expected_load(), rcodes["v0x"]),
        "")
    chk("R 码表(v1 R01-R09+ZOMBIE) 单源==docs §4 码表",
        all(c in doc1 for c in rcodes["v1"]),
        "缺: %s" % [c for c in rcodes["v1"] if c not in doc1])
    return ok, lines


def xinka_check_src():
    return open(CHECKER, encoding="utf-8").read()


def expected_load():
    return json.load(open(EXPECTED, encoding="utf-8"))


def _codes_in_checker(src, codes):
    """R 码表（v0.x）：逐码在校验器源码里在场（判官负责行为面）。"""
    return all(c in src for c in codes if c.startswith("R"))


def _expected_codes_in(expected, codes):
    """基准文件里出现的每个规则码都得在单源码表内。"""
    flat = sorted({c for v in expected.values() for c in v})
    return all(c in codes for c in flat)


def _enum_behavior(xinka_check, field, allowed, code):
    """枚举行为锁：允许值零错；表外值必须报对应码。"""
    for v in allowed:
        card = _probe_card(**{field: v})
        errors, _ = xinka_check.check_card(card)
        if any(e.startswith(code) for e in errors):
            return False
    card = _probe_card(**{field: "__越表值__"})
    errors, _ = xinka_check.check_card(card)
    return any(e.startswith(code) for e in errors)


def _tier_behavior(xinka_check, allowed):
    for v in allowed:
        card = _probe_card(xinka_version="0.2", trust_level="verified")
        card["verification"]["sources"] = [
            {"url": "https://a.example/1", "tier": v},
            {"url": "https://b.example/2", "tier": v},
            {"url": "https://c.example/3", "tier": "first-party"}]
        card["evidence"] = [{"url": "https://a.example/1", "quote": "足够长的引文占位内容",
                             "sha256": "0" * 64, "fetched_at": "2026-12-02T00:00:00Z"}]
        errors, _ = xinka_check.check_card(card)
        if any("R9 源分级非法" in e for e in errors):
            return False
    card = _probe_card(xinka_version="0.2", trust_level="verified")
    card["verification"]["sources"] = [
        {"url": "https://a.example/1", "tier": "__越表值__"},
        {"url": "https://b.example/2", "tier": "media"},
        {"url": "https://c.example/3", "tier": "first-party"}]
    card["evidence"] = [{"url": "https://a.example/1", "quote": "足够长的引文占位内容",
                         "sha256": "0" * 64, "fetched_at": "2026-12-02T00:00:00Z"}]
    errors, _ = xinka_check.check_card(card)
    return any("R9 源分级非法" in e for e in errors)


def _probe_card(**over):
    card = {
        "xinka_version": "0.3", "card_type": "knowledge",
        "claim": "等价锁探针断言（占位）", "source_url": "https://probe.example/eq",
        "collected_at": "2026-12-02T00:00:00Z", "trust_level": "pending",
        "freshness_until": "2028-12-02T00:00:00Z", "position": "probe/equiv/lock",
        "verification": {"method": "single/partial source",
                         "sources": [], "checked_at": None},
    }
    card.update(over)
    return card


def main():
    args = sys.argv[1:]
    run_judge = "--equiv" not in args or "--judge" in args
    run_equiv = "--judge" not in args or "--equiv" in args
    ok = True
    if run_judge:
        jok, jlines = judge()
        print("== 回归判官（good 零错 / bad 错误码逐张对上 expected_errors.json）==")
        for l in jlines:
            print("  " + l)
        ok = ok and jok
    if run_equiv:
        eok, elines = equivalence()
        print("== 口径等价锁（单源==xinka_check==schema==docs）==")
        for l in elines:
            print("  " + l)
        ok = ok and eok
    print("\nrun_regression: %s" % ("全过 ✓" if ok else "有红 ✗"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
