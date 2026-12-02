#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X2 回归：xinka_http 请求体 framing 闸（socket 级）。
负/非数 Content-Length 不挂死（400+断连）；超限 413 且残字节不串台进下一条
keep-alive 请求；正常请求不受影响。语法兼容 Python 3.8。
"""
import os
import socket
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

# ④N-01 共享密钥闸在场（2026-12-02 修件三批）：启动缺钥即拒——本件注入一次性测试钥，
# 各请求带同钥鉴权头（假请求也带，残字节串台才能被 200 判据抓到）。
TEST_TOKEN = "framing-selftest-key-0123456789abcdef"
os.environ["XINKA_MCP_TOKEN"] = TEST_TOKEN

import xinka_http  # noqa: E402

AUTH = ("Authorization: Bearer %s\r\n" % TEST_TOKEN).encode()


class TestHttpFraming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), xinka_http.MCPHandler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def _send(self, payload, wait=3.0):
        s = socket.create_connection(("127.0.0.1", self.port), timeout=wait)
        s.settimeout(wait)
        s.sendall(payload)
        chunks = []
        try:
            while True:
                b = s.recv(65536)
                if not b:
                    break
                chunks.append(b)
        except socket.timeout:
            chunks.append(b"<TIMEOUT>")
        s.close()
        return b"".join(chunks)

    def test_normal_post_ok(self):
        body = b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
        resp = self._send(b"POST /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"Connection: close\r\n"
                          b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.assertIn(b"200 OK", resp.split(b"\r\n", 1)[0])
        self.assertIn(b"xinka_make_card", resp)

    def test_negative_content_length_no_hang(self):
        # 病状锁：负 CL 曾 read(-1) 挂死请求线程（无应答）
        resp = self._send(b"POST /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"Content-Length: -1\r\n\r\n")
        self.assertNotIn(b"<TIMEOUT>", resp, "负 Content-Length 挂死（应有应答）")
        self.assertIn(b"400", resp.split(b"\r\n", 1)[0])

    def test_nonnumeric_content_length(self):
        resp = self._send(b"POST /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"Content-Length: abc\r\n\r\n")
        self.assertIn(b"400", resp.split(b"\r\n", 1)[0])

    def test_over_limit_no_cross_talk(self):
        # 病状锁：超限 body 不消费时，残字节曾被当下一条请求解析出 200（串台）
        fake = b"GET /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"\r\n"
        resp = self._send(b"POST /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"Content-Length: 2000000\r\n\r\n" + fake)
        self.assertIn(b"413", resp)
        self.assertEqual(resp.count(b"HTTP/1.1 200"), 0,
                         "残字节串台：body 里的假请求拿到了 200")

    def test_normal_after_bad(self):
        # 正常请求不受影响（新连接照常工作）
        body = b'{"jsonrpc":"2.0","id":2,"method":"initialize","params":{}}'
        resp = self._send(b"POST /mcp HTTP/1.1\r\nHost: t\r\n" + AUTH + b"Connection: close\r\n"
                          b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.assertIn(b"200 OK", resp.split(b"\r\n", 1)[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
