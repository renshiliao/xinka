#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patrol.py — Xinka 参考实现安装巡检（开源最小件）

用法:
    python3 patrol.py restrain          # 环境约束巡检：全绿 = 安装成功

restrain 子命令逐项体检（Python 版本 / 工具件与 schema 在位 / 校验器真跑 /
样例卡与示例卡过闸 / 双闸与保鲜闸真跑 / 3.8 兼容静态门），逐项 ✅/✗ 输出：
全绿 exit 0；任一项红 exit 1；未知子命令 exit 2。

Created by Ren Shiliao (任世燎) · 2026 · xinka.ai
"""

import ast
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable or "python3"

TOOLS = [
    "tools/xinka_check.py",
    "tools/xinka_pipeline.py",
    "tools/xinka_query.py",
    "tools/xinka_evidence.py",
    "tools/md2xinka.py",
    "tools/xinka_mcp.py",
    "tools/xinka_http.py",
]
SCHEMAS = [
    "schema/xinka-0.1.schema.json",
    "schema/xinka-0.2.schema.json",
    "schema/xinka-0.3.schema.json",
    "schema/xinka-1.0.0.schema.json",
]
SAMPLE_CARDS = [
    "examples/good/good-01.json",
    "示例卡/物理-照度.json",
    "示例卡/物理-光通量.json",
    "示例卡/物理-发光强度.json",
    "示例卡/物理-亮度.json",
    "示例卡/物理-色温.json",
]
EXTRA_FILES = ["示例卡/六要表.md"]


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def check_python():
    ok = sys.version_info >= (3, 8)
    return ok, "Python %d.%d.%d（需 >=3.8）" % sys.version_info[:3]


def check_files(files, label):
    missing = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
    return (not missing, "%d/%d 在位" % (len(files) - len(missing), len(files))
            + ("" if not missing else " — 缺: %s" % missing))


def check_validator(paths):
    """校验器真跑：逐件过 tools/xinka_check.py，要求 0 张未通过。"""
    r = run([PY, "tools/xinka_check.py"] + paths)
    ok = r.returncode == 0
    tail = (r.stdout or "").strip().splitlines()
    return ok, (tail[-1] if tail else "exit=%d" % r.returncode)


def check_review_gate():
    """双闸真跑：样例卡过 tools/background_review.sh，要求 exit 0。"""
    r = run(["bash", "tools/background_review.sh", "examples/good/good-01.json"])
    return r.returncode == 0, "background_review.sh 样例卡 exit=%d（0=过闸）" % r.returncode


def check_freshness_gate():
    """保鲜闸真跑：示例卡目录过 xinka_freshness_watch.sh，要求绿（exit 0）。"""
    r = run(["bash", "tools/xinka_freshness_watch.sh", "示例卡"])
    return r.returncode == 0, "xinka_freshness_watch.sh 示例卡 exit=%d（0=绿静默）" % r.returncode


# X4 静态门（2026-12-03）：运行件出现 3.9+ 专属 API/语法 = 版本承诺失真。
# 口径如实：AST 形检 + 正则形检，拦形不拦全——运行下限最终以 3.8 实跑为准。
# 扫描面=运行件（tools/examples/server/patrol.py）；测试件本体不扫（自测用例里含违禁词面）。
PY38_SCAN_DIRS = ["tools", "examples", "server"]
PY38_SCAN_FILES = ["patrol.py"]
PY38_PAREN_WITH_RE = re.compile(r"with\s*\([^)]*\)\s+as\s+\w+\s*,")  # 括号多上下文管理器（3.10+）


def scan_py38(root=None, paths=None):
    """静态扫 3.9+ 专属 API/语法（3.8 兼容门）。返回违规清单 [(文件, 说明), ...]。
    paths 显式给定则只扫这些件（测试自测用）；默认扫运行件。"""
    root = root or ROOT
    if paths is None:
        paths = [os.path.join(root, f) for f in PY38_SCAN_FILES]
        for d in PY38_SCAN_DIRS:
            dp = os.path.join(root, d)
            for dirpath, dirnames, filenames in os.walk(dp):
                dirnames[:] = [x for x in dirnames if x != "__pycache__"]
                paths += [os.path.join(dirpath, f) for f in sorted(filenames) if f.endswith(".py")]
    bad = []
    for p in paths:
        try:
            src = open(p, encoding="utf-8").read()
        except OSError as e:
            bad.append((p, "读取失败: %s" % e))
            continue
        rel = os.path.relpath(p, root)
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            bad.append((rel, "语法解析不过（3.8 必崩·疑 3.10+ 语法）: %s" % e))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in ("removeprefix", "removesuffix"):
                bad.append((rel, "行 %d: %s（3.9+ API）" % (node.lineno, node.attr)))
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr) and (
                    isinstance(node.left, ast.Dict) or isinstance(node.right, ast.Dict)):
                bad.append((rel, "行 %d: 字典 | 合并（3.9+）" % node.lineno))
            if type(node).__name__ == "Match":
                bad.append((rel, "行 %d: match 语句（3.10+）" % node.lineno))
        for m in PY38_PAREN_WITH_RE.finditer(src):
            bad.append((rel, "行 %d: 括号多上下文管理器（3.10+·正则形检）"
                        % (src[:m.start()].count("\n") + 1)))
    return bad


def check_py38_static():
    bad = scan_py38()
    detail = "3.9+ API/语法 %d 处（0=清零）" % len(bad)
    if bad:
        detail += " — " + "; ".join("%s %s" % (p, why) for p, why in bad[:4])
    return (not bad, detail)


def patrol_restrain():
    items = [
        ("1.1 Python 版本", check_python),
        ("1.2 工具件在位", lambda: check_files(TOOLS, "tools")),
        ("1.3 schema 在位", lambda: check_files(SCHEMAS, "schema")),
        ("1.4 样例/样张在位", lambda: check_files(SAMPLE_CARDS + EXTRA_FILES, "samples")),
        ("1.5 校验器真跑（样例+样张全过）",
         lambda: check_validator(["examples/good/good-01.json"] + SAMPLE_CARDS[1:])),
        ("1.6 双闸真跑（写入前扫描）", check_review_gate),
        ("1.7 保鲜闸真跑（绿静默）", check_freshness_gate),
        ("1.8 静态门（3.8 兼容·3.9+ API/语法清零）", check_py38_static),
    ]
    bad = 0
    print("patrol restrain —— 安装巡检（共 %d 项）" % len(items))
    for name, fn in items:
        ok, detail = fn()
        print(("  ✅ " if ok else "  ✗ ") + name + " — " + detail)
        if not ok:
            bad += 1
    if bad:
        print("巡检 restrain: 红 %d 项——见上 ✗（全绿才算安装成功）" % bad)
        return 1
    print("巡检 restrain: 全绿 %d/%d = 安装成功" % (len(items), len(items)))
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] != "restrain":
        print(__doc__)
        return 2
    return patrol_restrain()


if __name__ == "__main__":
    sys.exit(main())
