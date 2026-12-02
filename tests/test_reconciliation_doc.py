#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X11 回归（机械检查）：追平对账表在仓、被 v2 §7-9 指名、候核登记恰 30 条、
映射行可复跑命令真跑对数、表内仓内指针落真件。语法兼容 Python 3.8。
"""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable or "python3"
DOC = os.path.join(ROOT, "docs", "追平对账表-20261202.md")
V2 = os.path.join(ROOT, "docs", "信卡标准-v2.0.0.md")


class ReconciliationDocTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = open(DOC, encoding="utf-8").read() if os.path.exists(DOC) else ""
        cls.v2 = open(V2, encoding="utf-8").read()

    def test_doc_exists_and_named_by_v2(self):
        self.assertTrue(os.path.exists(DOC), "对账表须在仓（docs/追平对账表-20261202.md）")
        self.assertIn("追平对账表-20261202.md", self.v2, "v2 §7-9 指名该配套件")
        self.assertIn("共 30 条", self.v2, "v2 §9.1 指认候核 30 条（本表逐条登记）")

    def test_houhe_30_rows(self):
        rows = re.findall(r"^\| (H\d\d) \|", self.doc, re.M)
        self.assertEqual(len(rows), 30, "候核登记恰 30 条: %d" % len(rows))
        self.assertEqual(rows, ["H%02d" % i for i in range(1, 31)], "H01-H30 连续零缺")

    def test_mapping_anchor_command_runs_with_claimed_counts(self):
        """映射行标「仓内可复跑」的命令真跑，且真数与表内登记一致。"""
        m = re.search(r"`(python3 tools/run_regression\.py)`", self.doc)
        self.assertIsNotNone(m, "映射表锚点行登记仓内可复跑命令")
        r = subprocess.run([PY, os.path.join(ROOT, "tools", "run_regression.py")],
                           capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        self.assertEqual(r.returncode, 0, "命令真跑全过:\n%s" % out[-500:])
        for claim in ("good 7/7", "bad 8/8"):
            self.assertIn(claim, self.doc, "映射行登记真数 %s" % claim)
            self.assertIn(claim, out, "真跑真数与登记一致 %s" % claim)

    def test_inrepo_pointers_resolve(self):
        """表内仓内指针（docs/ schema/ tools/ 前缀）逐条落到真件。"""
        paths = set(re.findall(r"`?((?:docs|schema|tools)/[\w.\-一-鿿]+\.\w+)`?", self.doc))
        self.assertTrue(paths, "表内应有仓内指针")
        for p in sorted(paths):
            self.assertTrue(os.path.exists(os.path.join(ROOT, p)),
                            "悬空指针（落不到真件）: %s" % p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
