#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X5 回归：抓取边界（只抓公网）。
- 本地起 http.server 证抓取被拒（连请求都不出）；
- 公网形 URL 放行逻辑单测（DNS 打桩，不出网）；
- 非法 scheme 拒（不触发解析）；
- 环回/私网/链路本地/组播/保留/未指定段按属性拦（地址一律由网段表达式生成，
  不落具体元数据 IP 字面）。
语法兼容 Python 3.8。
"""
import ipaddress
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import xinka_evidence as ev  # noqa: E402


class _CountingHandler(BaseHTTPRequestHandler):
    hits = []

    def do_GET(self):
        _CountingHandler.hits.append(self.path)
        body = b"internal-fixture"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def seg_addr(network, offset=1):
    """按网段表达式生成地址——测试不落具体字面（含元数据 IP）。"""
    return str(ipaddress.ip_network(network).network_address + offset)


def _gai_returning(ip):
    return [(2, 1, 6, "", (ip, 0))]


class TestFetchBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _CountingHandler.hits = []
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), _CountingHandler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        # URL 主机来自套接字实参，不在测试里落地址字面
        cls.local_url = "http://%s:%d/private" % cls.srv.server_address[:2]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_local_server_fetch_rejected(self):
        before = len(_CountingHandler.hits)
        with self.assertRaises(ev.FetchBlocked):
            ev.fetch_text(self.local_url)
        self.assertEqual(len(_CountingHandler.hits), before,
                         "被拦请求不该出连接（内网不得成引文 oracle）")

    def test_snapshot_gated(self):
        self.assertIsNone(ev.snapshot(self.local_url))

    def test_localhost_hostname_rejected(self):
        # 真解析（本机 hosts）→ 环回段 → 拒
        self.assertIsNotNone(ev.check_url_allowed("http://localhost:1/x"))

    def test_illegal_scheme_rejected_without_dns(self):
        for u in ("file:///etc/hosts", "ftp://example.com/x",
                  "gopher://example.com/x", "data:text/plain,hi"):
            with mock.patch("socket.getaddrinfo") as m:
                self.assertIsNotNone(ev.check_url_allowed(u), u)
                m.assert_not_called()  # 非法 scheme 不该触发解析

    def test_public_form_passes(self):
        # 公网形 URL 放行逻辑单测（DNS 打桩返回公网段地址，不出网）
        ip = seg_addr("8.0.0.0/8", 8)
        with mock.patch("socket.getaddrinfo", return_value=_gai_returning(ip)):
            self.assertIsNone(ev.check_url_allowed("https://public.example/doc"))

    def test_blocked_segments_rejected(self):
        # 环回/私网/链路本地/组播/保留/未指定——按属性段逐类拦
        for net, off in (("127.0.0.0/8", 1), ("10.0.0.0/8", 1), ("172.16.0.0/12", 1),
                         ("192.168.0.0/16", 1), ("169.254.0.0/16", 1),
                         ("224.0.0.0/4", 1), ("240.0.0.0/4", 1), ("0.0.0.0/8", 0)):
            ip = seg_addr(net, off)
            with mock.patch("socket.getaddrinfo", return_value=_gai_returning(ip)):
                self.assertIsNotNone(ev.check_url_allowed("http://x.example/"), net)

    def test_ipv4_mapped_v6_rejected(self):
        # IPv4 映射 IPv6（内嵌环回）连带查内嵌 v4——映射形不得绕闸
        embedded = seg_addr("127.0.0.0/8", 5)
        ip = "::ffff:" + embedded
        with mock.patch("socket.getaddrinfo", return_value=_gai_returning(ip)):
            self.assertIsNotNone(ev.check_url_allowed("http://x.example/"))

    def test_dns_failure_rejected(self):
        with mock.patch("socket.getaddrinfo", side_effect=OSError("no resolv")):
            self.assertIsNotNone(ev.check_url_allowed("http://no-such-host.invalid/"))

    def test_mixed_resolution_rejected(self):
        # 解析出多地址：任一落内网段即拒（混杂解析不放行）
        ips = [(2, 1, 6, "", (seg_addr("8.0.0.0/8", 9), 0)),
               (2, 1, 6, "", (seg_addr("10.0.0.0/8", 9), 0))]
        with mock.patch("socket.getaddrinfo", return_value=ips):
            self.assertIsNotNone(ev.check_url_allowed("http://x.example/"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
