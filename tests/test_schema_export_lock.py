#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X批3 X1 回归（机械锁面）：schema 件 == 仓内规范副本 == 钉死 sha256 三方全等（逐字节），
跨仓（xinka-mcp 侧）规范副本同值旁证；导出壳 --check 一步核真跑。

锁的是「机械导出」落真：手抄漂移 1 字节即红。语法兼容 Python 3.8。
"""
import hashlib
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable or "python3"
SCHEMA = os.path.join(ROOT, "schema", "xinka-1.0.0.schema.json")
CANON = os.path.join(ROOT, "tests", "data", "xinka-1.0.0-schema-canonical.json")
# 钉值=信卡库侧 M 批 N4 交付的规范副本实测 sha256（两仓同值，禁各自为政）。
PINNED = "76e7bb8aa506e0f570b43ecd88c75a70ab371f3cdf738b966b7960164bbdfa0f"
SIBLING_CANON = os.path.join(os.path.dirname(ROOT), "xinka-mcp", "tests", "data",
                             "xinka-1.0.0-schema-canonical.json")
SIBLING_EXPORT = os.path.join(os.path.dirname(ROOT), "xinka-mcp", "src",
                              "xinka_mcp", "export_schema.py")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


class SchemaExportLockTest(unittest.TestCase):
    def test_schema_bytes_equal_canonical(self):
        with open(SCHEMA, "rb") as f:
            a = f.read()
        with open(CANON, "rb") as f:
            b = f.read()
        self.assertEqual(a, b, "schema 件与仓内规范副本逐字节不等——机械导出未落真")

    def test_pinned_sha256(self):
        self.assertEqual(sha256_file(SCHEMA), PINNED,
                         "schema 件 sha256≠钉值 %s" % sha256_file(SCHEMA))
        self.assertEqual(sha256_file(CANON), PINNED,
                         "仓内规范副本 sha256≠钉值 %s" % sha256_file(CANON))

    def test_sibling_canonical_same_pin(self):
        if not os.path.exists(SIBLING_CANON):
            self.skipTest("同级 xinka-mcp 仓不在场——跨仓同值旁证跳过（本仓三方锁不受影响）")
        self.assertEqual(sha256_file(SIBLING_CANON), PINNED,
                         "跨仓规范副本 sha256≠钉值（两仓同哈希破）")

    def test_export_wrapper_check(self):
        if not os.path.exists(SIBLING_EXPORT):
            self.skipTest("同源导出脚本不在场——跨仓 --check 跳过（等价锁不靠它也成立）")
        r = subprocess.run(
            [PY, os.path.join(ROOT, "tools", "export_schema.py"),
             "--check", "schema/xinka-1.0.0.schema.json"],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0,
                         "导出壳 --check 红:\n%s" % ((r.stdout or "") + (r.stderr or "")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
