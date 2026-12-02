#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools/export_schema.py — schema/xinka-1.0.0.schema.json 机械导出跨仓复用壳

同源实现=同级 xinka-mcp 仓 src/xinka_mcp/export_schema.py（单源=contract.DRAFT_SCHEMA
确定性渲染）。本壳不复制渲染逻辑（复制=第二个真相会漂移），只定位同源脚本并转跑同一步。

用法（跨仓运行法：xinka-mcp 仓克隆到同级 ../xinka-mcp/ 后一步复跑）：
  python3 tools/export_schema.py                      # 渲染到 stdout
  python3 tools/export_schema.py --write schema/xinka-1.0.0.schema.json
  python3 tools/export_schema.py --check schema/xinka-1.0.0.schema.json
  python3 tools/export_schema.py --sha256

产物三方对账（进回归 tests/test_schema_export_lock.py）：
  schema/xinka-1.0.0.schema.json == tests/data/xinka-1.0.0-schema-canonical.json
  == 钉死 sha256 76e7bb8aa506e0f570b43ecd88c75a70ab371f3cdf738b966b7960164bbdfa0f（xinka-mcp 侧规范副本同值）。

如实边界：本壳只管定位与转调；渲染口径以同源脚本为准。同源不在场即报错退出
（不装作能离线导出），报错里写明跨仓取法。语法兼容 Python 3.8。
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIBLING = os.path.join(os.path.dirname(ROOT), "xinka-mcp")
EXPORT = os.path.join(SIBLING, "src", "xinka_mcp", "export_schema.py")
PY = sys.executable or "python3"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not os.path.exists(EXPORT):
        sys.stderr.write(
            "同源导出脚本不在场：%s\n"
            "跨仓运行法：把 xinka-mcp 仓克隆到同级 %s/ 再跑本壳。\n"
            "（同源=contract.DRAFT_SCHEMA 单源渲染；本壳不复制渲染逻辑，"
            "缺同源就如实报缺，不给次品。）\n" % (EXPORT, SIBLING))
        return 2
    # -B：不在同源仓里落字节码缓存（转跑不污染他仓工作树）。
    r = subprocess.run([PY, "-B", EXPORT] + argv)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
