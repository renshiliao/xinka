#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 XinWang Contributors, Apache License, Version 2.0
"""网页校验器（validate.html）↔ CLI（tools/xinka_check.py）孪生闸 A/B 对测。

同一份卡两路各判一遍，逐卡比对（错误码多重集 + 过/拒判定）必须同判。
版本闸判据以 CLI（tools/xinka_check.py 数值元组）为准绳，网页随修；
本脚本即「修一刀浇两棵树」的机械锁——网页版本闸删特性/回退 startsWith 即红。

用法：
  python3 tools/twin_ab_check.py            # 全对测（同判 exit 0；任一卡两判 exit 1）
  python3 tools/twin_ab_check.py --html PATH # 指定 validate.html 副本（变异测试用）
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CLI = os.path.join(HERE, "xinka_check.py")

# ---- 对测语料：版本族（本刺主面）＋形制代表卡 ----
BASE = {
    "card_type": "knowledge",
    "claim": "照度是单位面积上的光通量，单位勒克斯",
    "source_url": "https://example.com/physics",
    "collected_at": "2026-11-01T10:00:00+08:00",
    "trust_level": "verified",
    "freshness_until": "2027-11-01T10:00:00+08:00",
    "position": "physics/lighting/01",
    "verification": {
        "method": "three-source cross-check",
        "sources": [
            {"url": "https://example.com/a", "tier": "first-party"},
            {"url": "https://example.com/b", "tier": "media"},
            {"url": "https://example.com/c", "tier": "aggregator"},
        ],
        "checked_at": "2026-11-02T10:00:00+08:00",
    },
}
EVID = [{
    "quote": "照度等于光通量除以面积，单位为勒克斯",
    "sha256": "a" * 64,
    "url": "https://example.com/a",
}]


def card(version, evidence=False, **over):
    c = dict(BASE)
    c["xinka_version"] = version
    if evidence:
        c["evidence"] = list(EVID)
    c.update(over)
    return c


CORPUS = [
    ("0.2-无引文", card("0.2")),
    ("0.2-带引文", card("0.2", evidence=True)),
    ("0.3-verified-无引文", card("0.3")),
    ("0.4-无引文", card("0.4")),
    ("0.10-无引文", card("0.10")),
    ("0.25-无引文", card("0.25")),
    ("0.30-无引文", card("0.30")),
    ("2.0.0", card("2.0.0")),
    ("1.0.0", card("1.0.0")),
    ("0.2.9", card("0.2.9")),
    ("abc", card("abc")),
    ("0.3-empirical-免绑", card("0.3", evidence=False, trust_level="empirical",
                            verification={"method": "复现步骤", "sources": [],
                                          "checked_at": "2026-11-02T10:00:00+08:00"})),
    ("0.1-免绑", card("0.1")),
    ("0.10-empirical-免绑", card("0.10", evidence=False, trust_level="empirical",
                             verification={"method": "复现步骤", "sources": [],
                                           "checked_at": "2026-11-02T10:00:00+08:00"})),
]

JS_RUNNER = r"""
const fs = require('fs');
const { checkCard } = require(process.argv[1]);
const corpus = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = corpus.map(([name, card]) => {
  const r = checkCard(card);
  return { name, errors: r.errors, warnings: r.warnings };
});
process.stdout.write(JSON.stringify(out));
"""


def extract_web_checkcard(html_path):
    html = open(html_path, encoding="utf-8").read()
    i = html.index("const REQUIRED = [")
    j = html.index("function runCheck()")
    return html[i:j]


def r_codes(texts):
    codes = []
    for t in texts:
        m = re.match(r"(R\d+)\b", t.strip())
        codes.append(m.group(1) if m else "?")
    return sorted(codes)


def cli_judge(card_obj):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(card_obj, f, ensure_ascii=False)
        path = f.name
    try:
        r = subprocess.run([sys.executable, CLI, path], capture_output=True, text=True)
        errs = [m.group(1) for l in r.stdout.splitlines()
                for m in [re.match(r"\s*ERROR\s+(R\d+)\b", l)] if m]
        warns = [m.group(1) for l in r.stdout.splitlines()
                 for m in [re.match(r"\s*WARN\s+(R\d+)\b", l)] if m]
        return errs, warns
    finally:
        os.unlink(path)


def main():
    html_path = os.path.join(REPO, "validate.html")
    if "--html" in sys.argv:
        html_path = sys.argv[sys.argv.index("--html") + 1]
    with tempfile.TemporaryDirectory(prefix="twin-ab-") as td:
        mod = os.path.join(td, "web_check.js")
        with open(mod, "w", encoding="utf-8") as f:
            f.write(extract_web_checkcard(html_path) + "\nmodule.exports = { checkCard };\n")
        corpus_path = os.path.join(td, "corpus.json")
        with open(corpus_path, "w", encoding="utf-8") as f:
            json.dump(CORPUS, f, ensure_ascii=False)
        r = subprocess.run(["node", "-e", JS_RUNNER, mod, corpus_path],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("web 侧执行失败:", r.stderr[:400])
            return 2
        web_rows = json.loads(r.stdout)

    diff = 0
    for (name, card_obj), w in zip(CORPUS, web_rows):
        c_errs, c_warns = cli_judge(card_obj)
        w_codes, c_codes = r_codes(w["errors"]), r_codes(c_errs)
        same = (w_codes == c_codes) and bool(w["errors"]) == bool(c_errs)
        if not same:
            diff += 1
        print(f"{'同判' if same else '两判'} {name}: web={w_codes or '过'} cli={c_codes or '过'}")
    print(f"\nA/B 对测 {len(CORPUS)} 卡：{len(CORPUS)-diff} 同判 / {diff} 两判")
    return 0 if diff == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
