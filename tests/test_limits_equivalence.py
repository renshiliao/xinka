#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X9 回归（等价锁面）：口径单源==xinka_check==schema==docs 四处对账全过；
判官面（good/bad 夹具）由 tools/run_regression.py 承担，此处一并锁真跑。
X批3 X2 补钉：口径单源文本 sha256 钉死（跨仓 parity 测试同钉同值，两仓同哈希）。
语法兼容 Python 3.8。
"""
import hashlib
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import run_regression  # noqa: E402

PY = sys.executable or "python3"
CANON = os.path.join(ROOT, "tools", "limits_canonical.json")
# 钉值=口径单源文本实测 sha256；xinka-mcp 侧 tests/test_limits_parity.py 钉同一值。
CANON_PINNED = "03fc18eac46ee833a41e14f1d3f276c5389efce6f20ba950b8a75403792cb7bd"


class LimitsEquivalenceTest(unittest.TestCase):
    def test_equivalence_all_green(self):
        ok, lines = run_regression.equivalence()
        bad = [l for l in lines if l.startswith("✗")]
        self.assertTrue(ok, "等价锁红:\n%s" % "\n".join(bad))

    def test_judge_all_green(self):
        ok, lines = run_regression.judge()
        bad = [l for l in lines if l.startswith("✗")]
        self.assertTrue(ok, "判官红:\n%s" % "\n".join(bad))

    def test_run_regression_cli_one_shot(self):
        r = subprocess.run([PY, os.path.join(ROOT, "tools", "run_regression.py")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0,
                         "一行命令全过（README 承诺的入口）:\n%s" % ((r.stdout or "") + (r.stderr or "")))

    def test_limits_canonical_pinned_sha256(self):
        with open(CANON, "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(got, CANON_PINNED,
                         "口径单源 sha256≠钉值（跨仓 parity 同钉此值）: %s" % got)


if __name__ == "__main__":
    unittest.main(verbosity=2)
