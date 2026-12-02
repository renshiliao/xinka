#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X批3 X1 回归（出货面 grep 锁）：口径句改口不许回漂。

锁两条（行级）：
  1. 「机械导出」句必须后跟真命令/真脚本名（export_schema.py 或 python3 命令）——
     无命令自述=命名约定冒充机械关系，红。
  2. 「互通」旧句零残留：带「互通」的行必须带实况限定（分流/互拒/无自动转换/读作/改读/
     繁简互通），无限定=旧「版本头互通」类断言回漂，红。
     唯一豁免面=docs/信卡标准-v1.0.0.md 冻结正文（该件头横幅立有「正文一字不动」契约；
     其中唯一旧句由同件头横幅改读句就地降调——豁免不是白拿：改读句在场由锁 3 机器盯着）。
  3. v1 冻结正文含「互通」旧句 ⇒ 同件头横幅必须带改读句（读作+分流）——旧句不许无更正站岗。

扫描面=仓内发布面（md/html/json/py/sh/…），测试件本体不扫（自测用例含锁词面，
同 patrol 静态门口径）。行级锁如实边界：跨行折行的断言句不在本锁内（拦行不拦全）。
语法兼容 Python 3.8。
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1_DOC = os.path.join(ROOT, "docs", "信卡标准-v1.0.0.md")
V1_H1 = "# 信卡机读标准 v1.0.0"
# 三处同步体（v2 正本＋两页嵌文）＝哈希级同步件，正文冻结（与站侧部署面协同后同改）——
# 其中「版本头互通」旧句是冻结遗留，豁免面收窄到该精确句；遗留不许静默（锁 4 盯对账表）。
FROZEN_TRIO = {
    os.path.join("docs", "信卡标准-v2.0.0.md"),
    "standard.html",
    "信卡标准.html",
}
FROZEN_RESIDUE = "版本头互通"
RECON_DOC = os.path.join(ROOT, "docs", "追平对账表-20261202.md")
PENDING_MARK = "待与站侧部署协同后同改"
SKIP_DIRS = {"tests", ".git", "__pycache__", "out", "verify-out", "备份", "node_modules"}
# 实况限定词：带这些词的「互通」句=已按现实口径改写（分流/互拒/无自动转换），非旧断言。
QUALIFIERS = ("分流", "互拒", "无自动转换", "读作", "改读", "繁简互通")


def iter_scan_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            try:
                with open(path, "rb") as f:
                    raw = f.read()
                if b"\x00" in raw:
                    continue
                text = raw.decode("utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            yield os.path.relpath(path, ROOT), text


def v1_head_and_body(text):
    """v1 冻结件拆两段：H1 之前=头（横幅可加改读句），H1 起=正文（一字不动契约面）。"""
    idx = text.find(V1_H1)
    if idx < 0:
        return text, ""
    return text[:idx], text[idx:]


class StandardWordingTest(unittest.TestCase):
    def test_jichu_daochu_must_carry_command(self):
        """「机械导出」句必须后跟真命令/真脚本名。"""
        bad = []
        for rel, text in iter_scan_files():
            for i, line in enumerate(text.splitlines(), 1):
                if "机械导出" in line and "export_schema.py" not in line and "python3" not in line:
                    bad.append("%s:%d %s" % (rel, i, line.strip()[:80]))
        self.assertEqual(bad, [], "「机械导出」无命令自述（命名约定冒充机械关系）:\n%s"
                         % "\n".join(bad))

    def test_hutong_old_claim_zero_residue(self):
        """带「互通」的行必须带实况限定；v1 冻结正文豁免（由锁 3 盯改读句）；
        三件同步体冻结遗留的「版本头互通」精确句豁免（由锁 4 盯对账表）。"""
        bad = []
        for rel, text in iter_scan_files():
            for i, line in enumerate(text.splitlines(), 1):
                if "互通" not in line:
                    continue
                if any(q in line for q in QUALIFIERS):
                    continue
                if os.path.join("docs", "信卡标准-v1.0.0.md") == rel:
                    _, body = v1_head_and_body(text)
                    if line in body.splitlines():
                        continue  # 冻结正文豁免面（旧句由头横幅改读句更正，锁 3 盯）
                if rel in FROZEN_TRIO and FROZEN_RESIDUE in line:
                    continue  # 同步体冻结遗留豁免面（锁 4 盯对账表 pending 句）
                bad.append("%s:%d %s" % (rel, i, line.strip()[:80]))
        self.assertEqual(bad, [], "「互通」旧句残留（无实况限定）:\n%s" % "\n".join(bad))

    def test_v1_frozen_body_old_claim_has_banner_correction(self):
        """v1 冻结正文有「互通」旧句 ⇒ 同件头横幅必须带改读句（读作+分流）。"""
        with open(V1_DOC, encoding="utf-8") as f:
            text = f.read()
        head, body = v1_head_and_body(text)
        if "互通" not in body:
            return  # 正文已无旧句——改读句不必在场（如实：本锁随旧句存亡）
        self.assertIn("读作", head, "v1 头横幅缺改读句（读作）——旧句在冻结正文里无更正站岗")
        self.assertIn("分流", head, "v1 头横幅缺改读句（分流）——旧句在冻结正文里无更正站岗")

    def test_frozen_trio_residue_not_silent(self):
        """三件同步体的「版本头互通」冻结遗留不许静默：对账表必须带 pending 句在案。"""
        residue = []
        for rel in sorted(FROZEN_TRIO):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                if FROZEN_RESIDUE in f.read():
                    residue.append(rel)
        if not residue:
            return  # 旧句已清——pending 句不必在场（本锁随旧句存亡）
        with open(RECON_DOC, encoding="utf-8") as f:
            recon = f.read()
        self.assertIn(FROZEN_RESIDUE, recon,
                      "同步体旧句在 %s 但对账表未点名「%s」——冻结遗留变静默" % (residue, FROZEN_RESIDUE))
        self.assertIn(PENDING_MARK, recon,
                      "对账表缺 pending 句（%s）——冻结遗留须登记处置法" % PENDING_MARK)


if __name__ == "__main__":
    unittest.main(verbosity=2)
