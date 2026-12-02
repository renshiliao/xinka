#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X3 回归：pipeline 目标文件 TOCTOU——双跑同 slug 恰好一成功+一显式冲突回执，
盘面无覆盖（卡面归属唯一成功者、索引恰 1 条、无残留临时件）。
网络口打桩（测试假件非真凭据）；落盘/双闸/校验器真跑；窗口定位用驱动内同步钩子。
语法兼容 Python 3.8。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRIVER = os.path.join(ROOT, "tests", "_x3_driver.py")
PY = sys.executable or "python3"


def run_round(tag_round):
    tmp = tempfile.mkdtemp(prefix="x3test")
    out_dir = os.path.join(tmp, "out")
    os.makedirs(out_dir)
    req = os.path.join(tmp, "req.json")
    json.dump({
        "claim": "X3 回归断言：占位知识条目",
        "sources": ["https://probe.example/x3"],
        "position": "probe/x3/concurrency",
        "quote": "X3 回归引文内容在此",
        "trust_level": "pending",
    }, open(req, "w", encoding="utf-8"), ensure_ascii=False)
    go = os.path.join(tmp, "go")
    # A 先跑，B 被停在落盘窗口里 1.5s——确定性复现 check-then-write 竞态
    procs = [subprocess.Popen(
        [PY, DRIVER, req, out_dir, go, "%s%d" % (tag_round, i), "0" if i == 1 else "1.5"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in (1, 2)]
    for _ in range(250):
        if all(os.path.exists(os.path.join(out_dir, "ready-%s%d" % (tag_round, i)))
               for i in (1, 2)):
            break
        time.sleep(0.02)
    open(go, "w").write("go")
    outs = []
    for p in procs:
        try:
            out, _ = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
        outs.append(out)
    idx_path = os.path.join(out_dir, "cards_index.json")
    idx = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else []
    cards = [f for f in os.listdir(out_dir)
             if f.endswith(".json") and f not in ("cards_index.json", "pipeline_report.json")]
    leftovers = [f for f in os.listdir(out_dir) if ".tmp" in f]
    return outs, idx, cards, leftovers, out_dir


class TestPipelineConcurrency(unittest.TestCase):
    def test_double_run_same_slug(self):
        for rnd in range(2):
            tag_round = "t%d" % rnd
            outs, idx, cards, leftovers, out_dir = run_round(tag_round)
            oks = [i for i, o in enumerate(outs) if "信卡合法" in o]
            conflicts = [i for i, o in enumerate(outs)
                         if ("先到先得" in o or "冲突" in o or "碰撞" in o)]
            self.assertEqual(len(oks), 1,
                             "round%d: 恰好一成功（实际 %d）outs=%r"
                             % (rnd, len(oks), [o[-400:] for o in outs]))
            self.assertEqual(len(conflicts), 1,
                             "round%d: 恰好一显式冲突回执（实际 %d）outs=%r"
                             % (rnd, len(conflicts), [o[-400:] for o in outs]))
            self.assertEqual(len(idx), 1, "round%d: 索引恰 1 条（盘面无覆盖）: %r" % (rnd, idx))
            self.assertEqual(len(cards), 1, "round%d: 卡文件恰 1 个: %r" % (rnd, cards))
            self.assertEqual(leftovers, [], "round%d: 临时件残留: %r" % (rnd, leftovers))
            # 盘面一致：卡面 claim 归属唯一成功者（后写者不得静默覆盖）
            winner_tag = "%s%d" % (tag_round, oks[0] + 1)
            card = json.load(open(os.path.join(out_dir, cards[0]), encoding="utf-8"))
            self.assertIn("（%s）" % winner_tag, card["claim"], "round%d: 卡面归属错乱" % rnd)


if __name__ == "__main__":
    unittest.main(verbosity=2)
