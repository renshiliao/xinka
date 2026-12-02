#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X4 回归：3.8 兼容静态门（patrol.scan_py38 是单一事实源）。
运行件 3.9+ 专属 API/语法清零；扫描器自测（违禁形进样必须被抓）。
口径如实：拦形不拦全——运行下限最终以 3.8 实跑为准。语法兼容 Python 3.8。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import patrol  # noqa: E402


def _scan_snippet(text):
    d = tempfile.mkdtemp(prefix="py38gate")
    p = os.path.join(d, "snippet.py")
    f = open(p, "w", encoding="utf-8")
    f.write(text)
    f.close()
    return patrol.scan_py38(root=d, paths=[p])


class TestPy38StaticGate(unittest.TestCase):
    def test_runtime_files_clean(self):
        bad = patrol.scan_py38()
        self.assertEqual(bad, [], "3.9+ API/语法未清零: %r" % (bad,))

    def test_scanner_catches_prefix_api(self):
        bad = _scan_snippet("x = 'www.example.com'\ny = x.removeprefix('www.')\n")
        self.assertTrue(any("removeprefix" in why for _, why in bad), bad)

    def test_scanner_catches_dict_union(self):
        bad = _scan_snippet("a = {'x': 1} | {'y': 2}\n")
        self.assertTrue(any("字典" in why for _, why in bad), bad)

    def test_scanner_catches_unparsable_syntax(self):
        # match 语句在 3.8/3.9 解析不过——须被当作违规（语法闸）
        bad = _scan_snippet("match 1:\n    case 1:\n        pass\n")
        self.assertTrue(bad, "match 语句未被拦")

    def test_scanner_clean_passes(self):
        bad = _scan_snippet(
            "d = 'www.example.com'\nprint(d[4:] if d.startswith('www.') else d)\n")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
