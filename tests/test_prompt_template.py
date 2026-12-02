#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X12 回归：官方提示词模板内示例 JSON 是过检形——整块抽出交 xinka_check.py
必须 1/1 通过；页脚口径与校验器规则数（R1-R12）一致。语法兼容 Python 3.8。
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable or "python3"
MD = os.path.join(ROOT, "prompts", "XINKA_AGENT_PROMPT.md")
CHECKER = os.path.join(ROOT, "tools", "xinka_check.py")


class PromptTemplateTest(unittest.TestCase):
    def setUp(self):
        self.md = open(MD, encoding="utf-8").read()

    def _blocks(self):
        return re.findall(r"```json\n(.*?)```", self.md, re.S)

    def test_template_json_passes_checker(self):
        blocks = self._blocks()
        self.assertEqual(len(blocks), 1, "模板内恰一个 json 示例块: %d" % len(blocks))
        tmp = tempfile.mkdtemp(prefix="x12test")
        card = os.path.join(tmp, "template_card.json")
        open(card, "w", encoding="utf-8").write(blocks[0])
        r = subprocess.run([PY, CHECKER, card], capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        self.assertEqual(r.returncode, 0, "模板照抄须过自家校验器 1/1:\n%s" % out)
        self.assertIn("1/1 通过", out, "校验器回执 1/1:\n%s" % out)

    def test_footer_rule_range_matches_checker(self):
        m = re.search(r"此模板与校验器（(R[\d\-R]+)）同源", self.md)
        self.assertIsNotNone(m, "页脚须声明与校验器同源")
        self.assertEqual(m.group(1), "R1-R12",
                         "页脚口径=校验器现行 R1-R12（校验器 docstring 列 R1-R12）")
        chk = open(os.path.join(ROOT, "tools", "xinka_check.py"), encoding="utf-8").read()
        self.assertIn("R12", chk, "校验器确实到 R12")
        self.assertNotIn("R13", chk, "校验器无 R13（页脚不得虚报范围）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
