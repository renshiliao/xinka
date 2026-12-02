#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修刺变异套件（X批1 X1-X5 ＋ X批2 X6-X13 ＋ X批3 两类一锁，各≥1 变异）：把修复点
机械删掉/回退（精确串替换；X11a 支持整件清空 wipe）→ 对应测试必须红；复原后必须绿。
全部替换都可机械复跑（本脚本即变异命令）。

用法:
    python3 tests/mutation_check.py             # 全跑
    python3 tests/mutation_check.py --only X3   # 只跑指定刺（前缀匹配）

口径如实：变异为「精确串替换」，每条先验唯一命中再动手；跑完无条件复原（finally）。
语法兼容 Python 3.8。
"""
import os
import subprocess
import sys
import shutil
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable or "python3"


def run_test(rel):
    # 稳健化（2026-12-03 修工复核）：系统 Python 可能把 .pyc 缓存配在仓外
    # （sys.pycache_prefix），同尺寸单字符变异＋同秒复原会让陈旧字节码蒙过复原核——
    # 每次子进程给一次性 PYTHONPYCACHEPREFIX，保证只按当前源码编译。
    cache = tempfile.mkdtemp(prefix="mut-pyc-")
    env = dict(os.environ, PYTHONPYCACHEPREFIX=cache)
    try:
        r = subprocess.run([PY, rel], cwd=ROOT, capture_output=True, text=True,
                           timeout=600, env=env)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    finally:
        shutil.rmtree(cache, ignore_errors=True)

# 每条 = 刺ID | 件 | 精确旧串 | 变异新串 | 回归测试件 | 变异命令人话
MUTATIONS = [
    {
        "id": "X1a",
        "刺": "X1",
        "path": "tools/xinka_pipeline.py",
        "old": 'ev.classify_tier(ns.get("url", ""), ns.get("tier"), ns.get("note") or "")',
        "new": 'ev.classify_tier(ns.get("url", ""), ns.get("tier"), ns.get("first_party_note", ""))',
        "test": "tests/test_note_contract.py",
        "cmd": '精确串替换 tools/xinka_pipeline.py: ns.get("note") or "" → ns.get("first_party_note", "")'
               "（pipeline 键名判定回退：正案 note 不再被读取）",
    },
    {
        "id": "X1b",
        "刺": "X1",
        "path": "tools/xinka_check.py",
        "old": '                if "first_party_note" in s:',
        "new": "                if False:",
        "test": "tests/test_note_contract.py",
        "cmd": "精确串替换 tools/xinka_check.py: 卡面旧键判定 if \"first_party_note\" in s: → if False:"
               "（校验器退回静默放行）",
    },
    {
        "id": "X2a",
        "刺": "X2",
        "path": "tools/xinka_http.py",
        "old": "        if n < 0:",
        "new": "        if n < -999999999:",
        "test": "tests/test_http_framing.py",
        "cmd": "精确串替换 tools/xinka_http.py: if n < 0: → if n < -999999999:（删负数 CL 闸）",
    },
    {
        "id": "X2b",
        "刺": "X2",
        "path": "tools/xinka_http.py",
        "old": "        if n > 1_000_000:",
        "new": "        if n > 999999999:",
        "test": "tests/test_http_framing.py",
        "cmd": "精确串替换 tools/xinka_http.py: if n > 1_000_000: → if n > 999999999:（删超限 413 闸）",
    },
    {
        "id": "X3",
        "刺": "X3",
        "path": "tools/xinka_pipeline.py",
        "old": "        os.link(tmp_fn, fn)",
        "new": "        os.replace(tmp_fn, fn); return None",
        "test": "tests/test_pipeline_concurrency.py",
        "cmd": "精确串替换 tools/xinka_pipeline.py: os.link(tmp_fn, fn) → os.replace(tmp_fn, fn); return None"
               "（回退 check-then-write：后写者静默覆盖）",
    },
    {
        "id": "X4",
        "刺": "X4",
        "path": "tools/xinka_pipeline.py",
        "old": '    return d[4:] if d.startswith("www.") else d',
        "new": '    return urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")',
        "test": "tests/test_py38_static_gate.py",
        "cmd": "精确串替换 tools/xinka_pipeline.py: startswith+切片 → str.removeprefix（换回 3.9+ API）",
    },
    {
        "id": "X5",
        "刺": "X5",
        "path": "tools/xinka_evidence.py",
        "old": '    reason = check_url_allowed(url)\n'
               '    if reason:\n'
               '        raise FetchBlocked("抓取边界拦下: " + reason)',
        "new": "    pass",
        "test": "tests/test_fetch_boundary.py",
        "cmd": "精确串替换 tools/xinka_evidence.py: fetch_text 的抓取边界闸三行 → pass（删 URL 闸）",
    },
    # —— X批2（X6-X13）——
    {
        "id": "X6",
        "刺": "X6",
        "path": "tools/xinka_pipeline.py",
        "old": "            if not _index_has_file(out_dir, os.path.basename(fn)):",
        "new": "            if False:",
        "test": "tests/test_crash_recovery.py",
        "cmd": "精确串替换 tools/xinka_pipeline.py: 碰撞辨孤儿 if not _index_has_file(...) → if False:"
               "（删崩溃恢复路径——重跑仍永久卡死）",
    },
    {
        "id": "X7a",
        "刺": "X7",
        "path": "server/guestbook_app.py",
        "old": '        c.execute("BEGIN IMMEDIATE")',
        "new": "        pass  # 变异：两步式（判定与插入不进同一事务）",
        "test": "tests/test_guestbook_race.py",
        "cmd": "精确串替换 server/guestbook_app.py: BEGIN IMMEDIATE → pass（限速判定与插入退回两步式）",
    },
    {
        "id": "X7b",
        "刺": "X7",
        "path": "server/guestbook_app.py",
        "old": '        c.execute("COMMIT")',
        "new": "        pass  # 变异：不提交（事务收口删掉）",
        "test": "tests/test_guestbook_race.py",
        "cmd": "精确串替换 server/guestbook_app.py: COMMIT → pass（删事务收口）",
    },
    {
        "id": "X8a",
        "刺": "X8",
        "path": "tools/xinka_query.py",
        "old": "        dated.sort(key=lambda r: r[0])",
        "new": "        dated.sort(key=lambda r: r[2])",
        "test": "tests/test_query_freshness.py",
        "cmd": "精确串替换 tools/xinka_query.py: 按时间序排序 → 按原始字符串排序（回退字符串序）",
    },
    {
        "id": "X8b",
        "刺": "X8",
        "path": "tools/xinka_query.py",
        "old": "    dated, skipped = [], []\n    for c in cards:",
        "new": "    dated, skipped = [], []\n    for c in cards[:1]:",
        "test": "tests/test_query_freshness.py",
        "cmd": "精确串替换 tools/xinka_query.py: 逐卡处理 → 只看首卡（回退 cards[0] 逻辑）",
    },
    {
        "id": "X9a",
        "刺": "X9",
        "path": "tools/xinka_check.py",
        "old": '                errors.append(f"R4 verified 卡须 >=3 个互不相同的互证来源（当前 {len(uniq)}）")',
        "new": "                pass  # 变异：删 R4 规则",
        "test": "tests/test_limits_equivalence.py",
        "cmd": "精确串替换 tools/xinka_check.py: R4 报错行 → pass（删校验器 R4 规则）",
    },
    {
        "id": "X9b",
        "刺": "X9",
        "path": "tools/limits_canonical.json",
        "old": '"标签值": {"min": 1, "max": 400,',
        "new": '"标签值": {"min": 1, "max": 401,',
        "test": "tests/test_limits_equivalence.py",
        "cmd": "精确串替换 tools/limits_canonical.json: 标签值 400 → 401（单源改值不回写 schema/docs）",
    },
    {
        "id": "X10a",
        "刺": "X10",
        "path": "xinka-opensource.html",
        "old": "三档沉底（活/休眠/归档）只沉底不删档；",
        "new": "30 天未用条目淘汰，被引用保护；",
        "test": "tests/test_oss_params.py",
        "cmd": "精确串替换 xinka-opensource.html: 真口径句 → 旧「30 天淘汰」句（旧句写回）",
    },
    {
        "id": "X10b",
        "刺": "X10",
        "path": "xinka-开源专题.html",
        "old": "三档沉底（活/休眠/归档）只沉底不删档；",
        "new": "30 天未用条目淘汰，被引用保护；",
        "test": "tests/test_oss_params.py",
        "cmd": "精确串替换 xinka-开源专题.html: 真口径句 → 旧「30 天淘汰」句（旧句写回）",
    },
    {
        "id": "X11a",
        "刺": "X11",
        "path": "docs/追平对账表-20261202.md",
        "wipe": True,
        "test": "tests/test_reconciliation_doc.py",
        "cmd": "清空 docs/追平对账表-20261202.md（删对账表内容）",
    },
    {
        "id": "X11b",
        "刺": "X11",
        "path": "docs/追平对账表-20261202.md",
        "old": "| H30 |",
        "new": "| Hx0 |",
        "test": "tests/test_reconciliation_doc.py",
        "cmd": "精确串替换 docs/追平对账表-20261202.md: | H30 | → | Hx0 |（删映射/候核行——30 条计数破）",
    },
    {
        "id": "X12",
        "刺": "X12",
        "path": "prompts/XINKA_AGENT_PROMPT.md",
        "old": '  "card_type": "knowledge",\n',
        "new": "",
        "test": "tests/test_prompt_template.py",
        "cmd": "精确串替换 prompts/XINKA_AGENT_PROMPT.md: 删模板示例卡 card_type 行",
    },
    {
        "id": "X13",
        "刺": "X13",
        "path": "users.html",
        "old": "——六要素缺一、时间没时区、引文长度/指纹不合形制，都当场拦（形制拦形不拦语义）；过期给降级提示；逐字引文比对与指纹复核走 reverify 命令，编造与否不承诺自动拦、留人工与复核核。",
        "new": "——孤证、编造、过期自动拦。",
        "test": "tests/test_users_wording.py",
        "cmd": "精确串替换 users.html: 降调句 → 旧「孤证、编造、过期自动拦」（旧承诺写回）",
    },
    # —— X批3（X1 架构面两类 + X2 跨仓锁一类）——
    {
        "id": "X批3-X1a",
        "刺": "X批3-X1",
        "path": "schema/xinka-1.0.0.schema.json",
        "old": '"$id": "xinka-1.0.0.schema.json"',
        "new": '"$id": "xinka-1.0.1.schema.json"',
        "test": "tests/test_schema_export_lock.py",
        "cmd": "精确串替换 schema/xinka-1.0.0.schema.json: $id 1.0.0 → 1.0.1（手改 1 字节——"
               "机械导出漂移）",
    },
    {
        "id": "X批3-X1b",
        "刺": "X批3-X1",
        "path": "README.md",
        "old": " 由契约单源 `contract.DRAFT_SCHEMA` 机械导出，导出脚本 "
               "[`tools/export_schema.py`](tools/export_schema.py)"
               "（跨仓复用壳，同源实现=信卡库侧 `src/xinka_mcp/export_schema.py`）：",
        "new": " 由契约单源 `contract.DRAFT_SCHEMA` 机械导出（自述即算）：",
        "test": "tests/test_standard_wording.py",
        "cmd": "精确串替换 README.md: 「机械导出」句去掉真脚本名 → 无命令自述（措辞回漂）",
    },
    {
        "id": "X批3-X2a",
        "刺": "X批3-X2",
        "path": "../xinka-mcp/src/xinka_core/validator.py",
        "old": "MAX_VALUE_CHARS = 400",
        "new": "MAX_VALUE_CHARS = 401",
        "test": "../xinka-mcp/tests/test_limits_parity.py",
        "cmd": "精确串替换 ../xinka-mcp/src/xinka_core/validator.py: MAX_VALUE_CHARS 400→401"
               "（跨仓口径值改一仓不回写）",
    },
]


def tail(out, n=2):
    lines = [l for l in out.strip().splitlines() if l.strip()]
    return " / ".join(l.strip()[:60] for l in lines[-n:]) or "(无输出)"


def run_one(m):
    path = os.path.join(ROOT, m["path"])
    src = open(path, encoding="utf-8").read()
    row = {"id": m["id"], "刺": m["刺"], "test": m["test"], "cmd": m["cmd"]}
    if m.get("wipe"):
        hits = 1 if src else 0
    else:
        hits = src.count(m["old"])
    if hits != 1:
        row.update(result="SKIP(旧串命中 %d 次≠1——变异前提坏)" % hits,
                   mutated="—", restored="—", ok=False)
        return row
    code0, out0 = run_test(m["test"])
    if code0 != 0:
        row.update(result="SKIP(基线就不绿: %s)" % tail(out0),
                   mutated="—", restored="—", ok=False)
        return row
    if m.get("wipe"):
        open(path, "w", encoding="utf-8").write("")
    else:
        open(path, "w", encoding="utf-8").write(src.replace(m["old"], m["new"], 1))
    try:
        code1, out1 = run_test(m["test"])
    finally:
        open(path, "w", encoding="utf-8").write(src)  # 无条件复原
    code2, out2 = run_test(m["test"])
    mutated_red = code1 != 0
    restored_green = code2 == 0
    row.update(result="红(红=%s)" % ("是" if mutated_red else "否"),
               mutated="exit=%d %s" % (code1, tail(out1)),
               restored="exit=%d %s" % (code2, tail(out2)),
               ok=mutated_red and restored_green)
    return row


def main():
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        only = args[args.index("--only") + 1:]
    selected = [m for m in MUTATIONS if (not only or any(m["id"].startswith(p) or m["刺"] == p
                                                         for p in only))]
    print("修刺变异套件（X批1+X批2+X批3）· 仓根: %s · 变异 %d 条" % (ROOT, len(selected)))
    print("格式: 刺ID | 回归测试命令 | 变异命令 | 变异后结果(红) | 复原后结果(绿)\n")
    rows = []
    for m in selected:
        print("—— %s 运行中……" % m["id"])
        row = run_one(m)
        rows.append(row)
        print("%s | python3 %s | %s | %s | %s" % (
            row["id"], row["test"], row["cmd"],
            row["mutated"] + " " + row["result"], row["restored"]))
        print("   变异后: %s" % row["mutated"])
        print("   复原后: %s" % row["restored"])
        print("   判定: %s\n" % ("✓ 变异红+复原绿" if row["ok"] else "✗ 未达证"))
    bad = [r for r in rows if not r["ok"]]
    print("== 变异汇总: %d 条 · 达证 %d · 未达证 %d ==" % (len(rows), len(rows) - len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
