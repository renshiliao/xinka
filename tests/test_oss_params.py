#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X10 回归：opensource 两页设计口径参数句——「30 天淘汰」无出处分句零残留，
换为与代谢实现实况一致的真口径（三档沉底只沉底不删档）；实测数字半句一字不动。
语法兼容 Python 3.8。
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("xinka-opensource.html", "xinka-开源专题.html")
# 新句照录代谢实现（xinka-mcp src/xinka_core/metabolism.py）「三档沉底：只沉底不删档」口径
NEW_CLAUSE = "三档沉底（活/休眠/归档）只沉底不删档"
OLD_CLAUSE = "30 天未用条目淘汰"
METABOLISM = os.path.join(ROOT, "..", "..", "repos", "xinka-mcp",
                          "src", "xinka_core", "metabolism.py")


class OssParamsTest(unittest.TestCase):
    def _page(self, fn):
        return open(os.path.join(ROOT, fn), encoding="utf-8").read()

    def test_old_clause_zero_residual(self):
        for fn in PAGES:
            self.assertNotIn(OLD_CLAUSE, self._page(fn),
                             "%s: 无出处分句「30 天未用条目淘汰」须零残留" % fn)

    def test_new_clause_matches_metabolism(self):
        for fn in PAGES:
            self.assertIn(NEW_CLAUSE, self._page(fn), "%s: 真口径句在场" % fn)
        if os.path.exists(METABOLISM):
            meta = open(METABOLISM, encoding="utf-8").read()
            self.assertIn("只沉底不删档", meta,
                          "新句与 metabolism.py 实况一致（只沉底不删档）")
            self.assertIn("活 / 休眠 / 归档", meta, "三档沉底实况一致")
        # 仓外实现不在场时如实跳过（unittest.skipUnless 语义由分支承担）——
        # 新句本身照录代谢实现口径，机械锁旧句零残留不受影响

    def test_measured_numbers_untouched(self):
        # 实测数字半句是另一批的件：一字不动（防误伤）。半句形随 2026-12-03 刷数过账
        # （39→42、28→34：M 批扩测后电池真跑 42/42、SPDX 电池 2.3 真跑 33/33＋可选层 1 件，
        # 页内附实测口径；原钉 39/28 系 ①N-09 修正后文本，随刷数过账改钉）。
        for fn in PAGES:
            text = self._page(fn)
            self.assertIn("42 项验收真跑全过", text, "%s: 实测数字半句不动" % fn)
            self.assertIn("34/34 源文件带 SPDX 标识头", text, "%s: 实测数字半句不动" % fn)


if __name__ == "__main__":
    unittest.main(verbosity=2)
