#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X1 回归：note/first_party_note 三层契约一致（schema↔pipeline↔evidence↔校验器）。
同一卡/同一入料：schema 形制、pipeline 归一、evidence 读取、校验器判词必须一致；
旧键别名行为锁定（接受并归一、禁静默丢、冲突显式报错）。
网络口全打桩（测试假件非真凭据），不出网。语法兼容 Python 3.8。
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import xinka_check as ck      # noqa: E402
import xinka_evidence as ev   # noqa: E402
import xinka_pipeline as pl   # noqa: E402

FIXED_TEXT = "占位正文：X1 回归引文内容在此，供引文绑定逐字比对使用。"


def schema_src_keys(version):
    path = os.path.join(ROOT, "schema", "xinka-%s.schema.json" % version)
    schema = json.load(open(path, encoding="utf-8"))
    props = schema["properties"]["verification"]["properties"]["sources"]["items"]["oneOf"][1]
    return set(props["properties"])


class TestNoteContract(unittest.TestCase):
    def setUp(self):
        self._fetch, self._snap = ev.fetch_text, ev.snapshot
        ev.fetch_text = lambda url, timeout=12: FIXED_TEXT
        ev.snapshot = lambda url, timeout=20: None

    def tearDown(self):
        ev.fetch_text, ev.snapshot = self._fetch, self._snap

    def _item(self, src):
        return {"claim": "X1 回归断言：源注记键名契约",
                "sources": [src], "position": "probe/x1/contract",
                "quote": "X1 回归引文内容在此", "trust_level": "pending"}

    def test_schema_canonical_note_key(self):
        # 形制权威：源条目键名=url/tier/note；旧键不是 schema 键（additionalProperties:false）
        for ver in ("0.2", "0.3"):
            keys = schema_src_keys(ver)
            self.assertEqual(keys, {"url", "tier", "note"}, ver)
            self.assertNotIn("first_party_note", keys, ver)

    def test_pipeline_reads_canonical_note(self):
        # 病状锁：schema 合法 note 键曾被 pipeline 判 R9 拒（读成了旧键）
        item = self._item({"url": "https://vendor-doc.example/spec",
                           "tier": "first-party", "note": "官方说明书原件"})
        card = pl.build_card(item, 1)
        errs, _ = pl.bind_evidence(item, card)
        self.assertEqual(errs, [])
        self.assertEqual(card["verification"]["sources"][0]["note"], "官方说明书原件")

    def test_alias_normalized_not_dropped(self):
        # 别名接受并归一（禁静默丢）：旧键值必须以 note 形落到卡面
        item = self._item({"url": "https://vendor-doc.example/spec",
                           "tier": "first-party", "first_party_note": "官方说明书原件"})
        card = pl.build_card(item, 1)
        errs, _ = pl.bind_evidence(item, card)
        self.assertEqual(errs, [])
        self.assertEqual(card["verification"]["sources"][0].get("note"), "官方说明书原件")
        self.assertNotIn("first_party_note", card["verification"]["sources"][0])

    def test_alias_conflict_is_explicit_error(self):
        # 两键同现且值不一致=显式报错（不猜、不静默择一）
        item = self._item({"url": "https://vendor-doc.example/spec", "tier": "first-party",
                           "note": "甲", "first_party_note": "乙"})
        card = pl.build_card(item, 1)
        errs, _ = pl.bind_evidence(item, card)
        self.assertTrue(any("键名分叉" in e for e in errs), errs)

    def test_note_absent_still_errors(self):
        # 无 note 无别名：照旧 R9 拒（键名收口不放松原判定）
        item = self._item({"url": "https://vendor-doc.example/spec", "tier": "first-party"})
        card = pl.build_card(item, 1)
        errs, _ = pl.bind_evidence(item, card)
        self.assertTrue(any("未附 note" in e for e in errs), errs)

    def test_checker_rejects_alias_on_card_face(self):
        # 判词一致：卡面旧键=校验器显式报错（与 schema additionalProperties:false 同刀）
        base = json.load(open(os.path.join(ROOT, "examples", "good", "good-01.json"),
                              encoding="utf-8"))
        c = json.loads(json.dumps(base))
        c["verification"]["sources"][0]["first_party_note"] = "别名旧键"
        errs, _ = ck.check_card(c)
        self.assertTrue(any("first_party_note" in e for e in errs), errs)

    def test_checker_rejects_unknown_source_key(self):
        base = json.load(open(os.path.join(ROOT, "examples", "good", "good-01.json"),
                              encoding="utf-8"))
        c = json.loads(json.dumps(base))
        c["verification"]["sources"][0]["wtf"] = "1"
        errs, _ = ck.check_card(c)
        self.assertTrue(any("额外字段" in e for e in errs), errs)

    def test_checker_note_key_passes(self):
        base = json.load(open(os.path.join(ROOT, "examples", "good", "good-01.json"),
                              encoding="utf-8"))
        errs, _ = ck.check_card(base)
        self.assertEqual(errs, [])

    def test_shipped_cards_use_canonical_keys(self):
        # 出货面：examples/ 示例卡源条目键名 ⊆ {url,tier,note}（旧键不落仓）
        for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "examples")):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for fn in filenames:
                if not fn.endswith(".json") or fn == "expected_errors.json":
                    continue
                path = os.path.join(dirpath, fn)
                card = json.load(open(path, encoding="utf-8"))
                ver = card.get("verification") or {}
                for s in (ver.get("sources") or []):
                    if isinstance(s, dict):
                        self.assertLessEqual(set(s), {"url", "tier", "note"}, path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
