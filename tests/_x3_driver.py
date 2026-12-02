#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X3 回归并发驱动（测试假件，非生产件）：双进程跑同一 slug。
用法: driver req.json out_dir go_file tag [dump_delay_sec]

网络口打桩（fetch/snapshot）；dump_delay>0 时在「写临时件」那一步停等——
把本写者确定性地停在 check-then-write 窗口内（测试同步钩子，不改判定逻辑）；
落盘/双闸/校验器全真跑。测试假件非真凭据。语法兼容 Python 3.8。
"""
import builtins
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import xinka_evidence as ev   # noqa: E402
import xinka_pipeline as pl   # noqa: E402


def main():
    req_path, out_dir, go_path, tag = sys.argv[1:5]
    dump_delay = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
    ev.fetch_text = lambda url, timeout=12: "占位正文：X3 回归引文内容在此，供引文绑定逐字比对使用。"
    ev.snapshot = lambda url, timeout=20: None
    req = json.load(open(req_path, encoding="utf-8"))
    req["claim"] = "X3 回归断言（%s）：占位知识条目" % tag
    my_req = os.path.join(os.path.dirname(out_dir), "req-%s.json" % tag)  # 不落 out_dir 污染盘面
    json.dump(req, open(my_req, "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(out_dir, "ready-" + tag), "w").write("ready")
    if dump_delay > 0:
        real_open = builtins.open

        def delayed_open(file, mode="r", *a, **kw):
            # 测试同步钩子：只停「写临时件」这一步——恰好卡进落盘窗口
            if ".tmp" in str(file) and "w" in str(mode):
                time.sleep(dump_delay)
            return real_open(file, mode, *a, **kw)

        builtins.open = delayed_open
    for _ in range(250):
        if os.path.exists(go_path):
            break
        time.sleep(0.02)
    pl.cmd_run(my_req, out_dir)


if __name__ == "__main__":
    main()
