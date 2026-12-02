#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xinka_http.py — Xinka 信卡 MCP · Streamable HTTP 传输桥（v2·SSE 兼容）

v2 变更（2026-10-03·超小爱兼容）：
  - 协议版本协商：回显客户端请求的 protocolVersion（2025-06-18/2025-03-26 均可）
  - SSE 应答：客户端 Accept 带 text/event-stream 时按 SSE 帧回（event: message）
  - GET /mcp 健康检查与 SSE 长连均支持

framing 口径（2026-12-03 修刺）：请求体长度只信 Content-Length 闸后确认的值——头可撒谎，
闸不让谎进 read。负数/非整数 CL = 400 并断连（绝不 read(-1) 挂死线程）；超上限（1MB）
= 413 并断连（不消费也不留残字节进下一条 keep-alive 请求——残字节串台在此收口）；
read 恒按闸后可信 n 读满。
鉴权（2026-12-02 修件三批·④N-01）：共享密钥闸——XINKA_MCP_TOKEN 环境变量注入（≥16 字节），
  请求须带 Authorization: Bearer *** 或 X-Xinka-Mcp-Key 头（常量时间比较）；缺 token 启动即拒。
  自述如实修正：本口非「只读不落库」——make_card 会落卡、xinka_freshness 会实扫目录；鉴权是唯一闸。
零依赖（stdlib only）· Created by Ren Shiliao（任世燎）
"""
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from xinka_mcp import handle  # noqa: E402

PORT = 8090
SERVER_INFO = {"name": "xinka", "version": "0.2"}

# 共享密钥（部署方注入）：缺钥/弱钥构造即拒（④N-01 应用层鉴权，挡面之外修根）
MCP_TOKEN_ENV = "XINKA_MCP_TOKEN"
MCP_TOKEN = os.environ.get(MCP_TOKEN_ENV, "")
if len(MCP_TOKEN) < 16:
    raise SystemExit(
        f"E: 缺 {MCP_TOKEN_ENV}（≥16 字节共享密钥）——启动即拒，不再裸奔。"
        f"生成：python3 -c \"import secrets;print(secrets.token_hex(32))\"")


class MCPHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _authed(self):
        """共享密钥闸：Bearer 或 X-Xinka-Mcp-Key 头，常量时间比较；失败 401。"""
        got = ""
        auth = self.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            got = auth[7:].strip()
        got = got or (self.headers.get("X-Xinka-Mcp-Key") or "").strip()
        return hmac.compare_digest(got, MCP_TOKEN)

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, Authorization, Accept, MCP-Protocol-Version, Mcp-Session-Id")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def _wants_sse(self):
        return "text/event-stream" in (self.headers.get("Accept") or "")

    def _send_json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_sse(self, obj):
        data = json.dumps(obj, ensure_ascii=False)
        body = f"event: message\ndata: {data}\n\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _deny(self):
        body = b'{"error":"unauthorized"}'
        self.send_response(401)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("WWW-Authenticate", "Bearer")
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._authed():
            return self._deny()
        # 健康检查/工具概览；带 SSE 头则按流式回一帧
        info = {
            "service": "xinka-mcp",
            "version": "0.2",
            "transport": "streamable-http",
            "protocolVersions": ["2025-06-18", "2025-03-26", "2024-11-05"],
            "tools": ["xinka_make_card", "xinka_check_card", "xinka_freshness"],
        }
        (self._send_sse if self._wants_sse() else self._send_json)(info)

    def _reject_close(self, code):
        """坏请求收口：回错误码并断连——不给残字节留进下一条请求的缝。"""
        self.send_response(code)
        self._cors()
        self.end_headers()
        self.close_connection = True

    def _read_exact(self, n):
        """按闸后确认的 n 读满 n 字节（短读续读；对端早断返回已读部分）。"""
        chunks, got = [], 0
        while got < n:
            chunk = self.rfile.read(n - got)
            if not chunk:
                break
            chunks.append(chunk)
            got += len(chunk)
        return b"".join(chunks)

    def do_POST(self):
        if not self._authed():
            return self._deny()
        # framing 闸（2026-12-03）：Content-Length 必须是可解析的非负整数才进 read
        raw_cl = self.headers.get("Content-Length", "0")
        try:
            n = int(raw_cl)
        except (TypeError, ValueError):
            n = -1
        if n < 0:
            # 负数/非整数 = 坏请求：400 并断连（防 read(-1) 挂死、防残字节串台）
            self._reject_close(400)
            return
        # 上限 1MB（DoS 防护：超大 body 直接 413，不整读入内存）
        if n > 1_000_000:
            # 超限 = 413 并断连——不消费 body 也绝不留残字节进下一条 keep-alive 请求
            self._reject_close(413)
            return
        try:
            raw = self._read_exact(n) or b"{}"
            req = json.loads(raw)
        except Exception:
            self._reject_close(400)
            return

        # 协议版本协商：回显客户端声明版本
        client_pv = None
        if isinstance(req, dict):
            client_pv = (req.get("params") or {}).get("protocolVersion")
        if not client_pv:
            client_pv = self.headers.get("MCP-Protocol-Version") or "2025-06-18"

        if isinstance(req, list):
            resp = []
            for x in req:
                r = self._dispatch(x, client_pv)
                if r is not None:
                    resp.append(r)
            (self._send_sse if self._wants_sse() else self._send_json)(resp)
        else:
            resp = self._dispatch(req, client_pv)
            if resp is None:
                # notification：202 空体（streamable-http 惯例）
                self.send_response(202)
                self.send_header("Content-Length", "0")
                self._cors()
                self.end_headers()
            else:
                (self._send_sse if self._wants_sse() else self._send_json)(resp)

    def _dispatch(self, req, client_pv):
        if not isinstance(req, dict):
            return None
        if req.get("method") == "initialize":
            rid = req.get("id")
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": client_pv,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            }}
        return handle(req)

    def log_message(self, format, *args):  # noqa: A002
        pass  # 静默


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), MCPHandler).serve_forever()
