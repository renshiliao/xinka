#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X6 回归：崩溃后卡↔索引撕裂可恢复，不永久卡死。
A 崩溃注入（卡落盘、索引未提交）→ B 重跑同请求收编进索引（崩溃恢复）；
C 孤儿卡异身位 → 显式回执带恢复指令（不静默死锁）；
D 真先到先得冲突（已登索引）→ 照旧显式拒，不放覆盖。
网络口打桩（测试假件非真凭据）；落盘/双闸/校验器真跑。语法兼容 Python 3.8。
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRIVER = os.path.join(ROOT, "tests", "_x6_driver.py")
PY = sys.executable or "python3"
CARD_FILES = ("cards_index.json", "pipeline_report.json")


def run_round(req, out, crash):
    r = subprocess.run([PY, DRIVER, req, out, "1" if crash else "0"],
                       capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def card_files(out):
    return sorted(f for f in os.listdir(out)
                  if f.endswith(".json") and f not in CARD_FILES)


class CrashRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="x6test")
        self.out = os.path.join(self.tmp, "out")
        os.makedirs(self.out)
        self.req = os.path.join(self.tmp, "req.json")
        self._write_req("X6 回归断言：崩溃中间态的卡与索引撕裂")

    def _write_req(self, claim):
        json.dump({
            "claim": claim,
            "sources": ["https://probe.example/x6"],
            "position": "probe/x6/crash",
            "quote": "X6 回归引文内容在此",
            "trust_level": "pending",
            "collected_at": "2026-12-02T00:00:00Z",
        }, open(self.req, "w", encoding="utf-8"), ensure_ascii=False)

    def _index(self):
        p = os.path.join(self.out, "cards_index.json")
        return json.load(open(p)) if os.path.exists(p) else []

    def test_crash_then_rerun_recovers(self):
        # A 崩溃注入：卡落盘、索引未提交
        rc, out1 = run_round(self.req, self.out, True)
        self.assertEqual(rc, 9, "崩溃注入应 exit=9: %r" % out1[-300:])
        self.assertEqual(len(card_files(self.out)), 1, "卡已落盘: %r" % card_files(self.out))
        self.assertEqual(self._index(), [], "索引未提交: %r" % self._index())
        # B 重跑同请求：收编进索引（不永久卡死）
        rc2, out2 = run_round(self.req, self.out, False)
        self.assertEqual(rc2, 0, "重跑不崩: %r" % out2[-300:])
        self.assertIn("崩溃恢复", out2, "重跑应显式回执崩溃恢复: %r" % out2[-400:])
        self.assertNotIn("slug 碰撞拦下", out2, "不得再走永久卡死的碰撞拒: %r" % out2[-400:])
        self.assertEqual(len(card_files(self.out)), 1, "不重造第二张卡")
        idx = self._index()
        self.assertEqual(len(idx), 1, "孤儿卡已收编进索引: %r" % idx)
        self.assertEqual(idx[0]["file"], card_files(self.out)[0], "索引登记的就是盘上孤儿卡")

    def test_orphan_other_identity_explicit_receipt(self):
        # C 异身位孤儿：显式回执带恢复指令（不是裸「碰撞拦下」死锁）
        orphan = {
            "xinka_version": "0.1", "card_type": "knowledge",
            "claim": "另一张卡的断言（与本次身位不同）",
            "source_url": "https://probe.example/other",
            "collected_at": "2026-12-02T00:00:00Z", "trust_level": "pending",
            "freshness_until": "2028-12-02T00:00:00Z", "position": "probe/x6/crash",
            "verification": {"method": "single/partial source",
                             "sources": ["https://probe.example/other"], "checked_at": None},
        }
        json.dump(orphan, open(os.path.join(self.out, "probe__x6__crash.json"),
                               "w", encoding="utf-8"), ensure_ascii=False)
        rc, out = run_round(self.req, self.out, False)
        self.assertEqual(rc, 0, "不裸崩: %r" % out[-300:])
        self.assertIn("孤儿卡待处置", out, "异身位孤儿须显式回执: %r" % out[-400:])
        self.assertIn("处置法", out, "回执须带恢复指令（禁永久卡死）: %r" % out[-400:])
        self.assertEqual(self._index(), [], "异身位不得误收编")

    def test_genuine_collision_first_wins(self):
        # D 已登索引的同身位卡=真冲突，照旧显式拒（收编不放覆盖）
        run_round(self.req, self.out, False)
        self.assertEqual(len(self._index()), 1)
        rc, out = run_round(self.req, self.out, False)
        self.assertEqual(rc, 0)
        self.assertIn("碰撞拦下", out, "真冲突照旧显式拒: %r" % out[-400:])
        self.assertEqual(len(card_files(self.out)), 1, "先到先得不覆盖")
        self.assertEqual(len(self._index()), 1, "索引不重复登记")


if __name__ == "__main__":
    unittest.main(verbosity=2)
