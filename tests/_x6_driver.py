#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X6 回归崩溃注入驱动（测试假件，非生产件）：跑 pipeline，crash=1 时在
「卡已落盘、索引未提交」那一点 os._exit——制造崩溃中间态。
网络口打桩（fetch/snapshot）；落盘/双闸/校验器全真跑。测试假件非真凭据。
用法: driver req.json out_dir crash(0|1)
语法兼容 Python 3.8。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import xinka_evidence as ev   # noqa: E402
import xinka_pipeline as pl   # noqa: E402

ev.fetch_text = lambda url, timeout=12: "占位正文：X6 回归引文内容在此，供引文绑定逐字比对使用。"
ev.snapshot = lambda url, timeout=20: None

req, out, crash = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
if crash:
    def _crash_at_index_commit(*a, **k):
        os._exit(9)   # 模拟崩溃：卡已 os.link 落盘、索引未提交
    pl._update_index = _crash_at_index_commit
pl.cmd_run(req, out)
