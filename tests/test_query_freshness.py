#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X8 回归：query freshness 到期序=时间序（Z/±HH:MM 混排归一）；逐卡处理——
缺字段/解析失败的卡显式不采，不整体吞。语法兼容 Python 3.8。
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import xinka_query  # noqa: E402


class QueryFreshnessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="x8test")
        # 00 无 freshness_until（排最前）；01 Z 形=06-01T00:00Z；02 偏移形=06-01T04:00Z
        # ——字符串序会把 02 排前（"2026-05-31" < "2026-06-01"），时间序真最早是 01
        self._card("00-nofield.json", {"claim": "无鲜期卡", "trust_level": "pending"})
        self._card("01-zform.json", {"claim": "Z 形卡", "trust_level": "pending",
                                     "freshness_until": "2026-06-01T00:00:00Z"})
        self._card("02-offsetform.json", {"claim": "偏移形卡", "trust_level": "pending",
                                          "freshness_until": "2026-05-31T23:00:00-05:00"})
        self._card("03-badtime.json", {"claim": "坏时戳卡", "trust_level": "pending",
                                       "freshness_until": "2026-06-01"})

    def _card(self, fn, obj):
        json.dump(obj, open(os.path.join(self.tmp, fn), "w", encoding="utf-8"),
                  ensure_ascii=False)

    def _stats(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            xinka_query.stats(self.tmp)
        return buf.getvalue()

    def test_time_order_not_string_order(self):
        out = self._stats()
        line = [l for l in out.splitlines() if l.startswith("最近到期")]
        self.assertEqual(len(line), 1, "最近到期恰一行（缺字段卡不吞全量）: %r" % out)
        self.assertIn("01-zform", line[0],
                      "真最早到期=Z 形 06-01T00:00Z（字符串序会错排偏移形）: %s" % line[0])
        self.assertNotIn("02-offsetform", line[0], "偏移形 06-01T04:00Z 非最早: %s" % line[0])

    def test_missing_field_card_not_swallow_all(self):
        out = self._stats()
        self.assertIn("最近到期", out, "首卡缺字段不得吞掉全量输出: %r" % out)
        bad = [l for l in out.splitlines() if "不采" in l and "00-nofield" in l and "缺字段" in l]
        self.assertEqual(len(bad), 1, "缺字段卡显式不采并注明: %r" % out)

    def test_bad_time_reported_not_silent(self):
        out = self._stats()
        bad = [l for l in out.splitlines() if "不采" in l and "03-badtime" in l and "解析失败" in l]
        self.assertEqual(len(bad), 1, "解析失败显式报不采: %r" % out)

    def test_parse_when_normalizes(self):
        a = xinka_query.parse_when("2026-06-01T00:00:00Z")
        b = xinka_query.parse_when("2026-05-31T23:00:00-05:00")
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertLess(a, b, "Z 形 00:00Z 早于 -05:00 的 04:00Z")
        self.assertIsNone(xinka_query.parse_when("2026-06-01"))
        self.assertIsNone(xinka_query.parse_when(None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
