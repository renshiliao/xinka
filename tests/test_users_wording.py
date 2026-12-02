#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X13 回归：users.html 把关口径与 start.html 同刀降调——形制拦＋reverify 承担
语义核，不承诺「自动拦编造」；旧句零残留。语法兼容 Python 3.8。
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class UsersWordingTest(unittest.TestCase):
    def setUp(self):
        self.users = open(os.path.join(ROOT, "users.html"), encoding="utf-8").read()
        self.start = open(os.path.join(ROOT, "start.html"), encoding="utf-8").read()

    def test_old_overpromise_gone(self):
        self.assertNotIn("孤证、编造、过期自动拦", self.users,
                         "旧承诺句（编造自动拦=空头支票）须零残留")

    def test_dialed_down_wording(self):
        self.assertIn("形制拦形不拦语义", self.users, "如实降调边界句在场")
        self.assertIn("reverify", self.users, "语义核走 reverify 的口径在场")
        self.assertIn("不承诺自动拦", self.users, "不承诺自动拦编造的口径在场")

    def test_consistent_with_start(self):
        # 两页同刀：都以「形制当场拦＋reverify 复核」为把关口径
        for name, text in (("users.html", self.users), ("start.html", self.start)):
            self.assertIn("reverify", text, "%s 把关口径含 reverify" % name)
            self.assertIn("不合形制", text, "%s 把关口径含形制拦" % name)
        self.assertNotIn("编造自动拦", self.start)
        self.assertNotIn("编造自动拦", self.users)


if __name__ == "__main__":
    unittest.main(verbosity=2)
