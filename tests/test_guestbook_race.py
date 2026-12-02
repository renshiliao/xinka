#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X7 回归：guestbook 限速判定与插入同事务——同 IP 并发只过一单（另一单 429）。
竞态确定性复现：包壳连接把写者停在「查窗口→插行」之间（测试同步钩子，不改判定逻辑）；
起真 HTTP 服务（127.0.0.1 本地回环，不出网）。语法兼容 Python 3.8。
"""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))

import guestbook_app  # noqa: E402


class _StallConn(object):
    """包壳连接：「查窗口」那句执行完先停等——把写者确定性停在 check-then-insert
    窗口内（测试同步钩子，不改判定逻辑）。"""

    def __init__(self, real, stall=0.5):
        self._real = real
        self._stall = stall

    def execute(self, sql, *a, **k):
        cur = self._real.execute(sql, *a, **k)
        if sql.strip().upper().startswith("SELECT MAX(CREATED)"):
            time.sleep(self._stall)
        return cur

    def __getattr__(self, name):
        return getattr(self._real, name)


class GuestbookRaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="x7test")
        guestbook_app.DB = os.path.join(self.tmp, "guestbook.db")
        self._orig_db = guestbook_app.db
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), guestbook_app.H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        guestbook_app.db = self._orig_db
        self.srv.shutdown()

    def _post(self, ip, i):
        data = json.dumps({"name": "t%d" % i, "content": "X7 回归留言 %d" % i}).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:%d/api/submit" % self.port, data=data,
            headers={"Content-Type": "application/json", "X-Real-IP": ip})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_concurrent_same_ip_one_pass(self):
        """同 IP 并发双发（停在竞态窗口内）：恰一单 200，另一单 429 显式限速回执。"""
        guestbook_app.db = lambda: _StallConn(self._orig_db())
        codes = []

        def worker(i):
            codes.append(self._post("203.0.113.9", i))

        ts = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(sorted(codes), [200, 429],
                         "同 IP 并发只过一单（另一单 429）: %r" % codes)
        n = self._rows()
        self.assertEqual(n, 1, "库内恰 1 行: %r" % n)

    def test_sequential_cooldown(self):
        """顺序两发：60s 窗口内第二单 429；窗口外（造旧时间戳）放行。"""
        self.assertEqual(self._post("203.0.113.9", 1), 200)
        self.assertEqual(self._post("203.0.113.9", 2), 429)
        self.assertEqual(self._post("203.0.113.8", 3), 200, "异 IP 不受同 IP 限速")
        c = self._orig_db()
        c.execute("UPDATE msgs SET created=created-61 WHERE ip='203.0.113.9'")
        c.close()
        self.assertEqual(self._post("203.0.113.9", 4), 200, "窗口外放行")
        self.assertEqual(self._rows(), 3)

    def _rows(self):
        c = self._orig_db()
        n = c.execute("SELECT COUNT(*) FROM msgs").fetchone()[0]
        c.close()
        return n


if __name__ == "__main__":
    unittest.main(verbosity=2)
