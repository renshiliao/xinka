#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Xinka 留言板后端（零依赖 stdlib·SQLite 存库·审核后上墙）
- POST /api/submit   提交留言（蜜罐+限速·入库存 pending）
- GET  /api/list     公开墙（只出 approved）
- GET  /health       健康检查
限速口径（如实）：同 IP 60 秒内一单；判定与插入同一 SQLite 写事务
（BEGIN IMMEDIATE），并发同 IP 只过一单。这只拦同库并发写，
不挡多机多 IP 分布式刷——那面另靠审核与蜜罐。
管理（SSH）：python3 admin.py list|approve ID|reject ID|stats
Xinka Guestbook v1.0 · Created by Ren Shiliao (任世燎) 2026
"""
import json
import re
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DB = "guestbook.db"
PORT = 8080
MAX_LEN = 1000
COOLDOWN = 60  # 同 IP 最短间隔秒


def db():
    # isolation_level=None（自动提交）——事务边界由调用方显式定（try_submit 的写事务）
    c = sqlite3.connect(DB, isolation_level=None)
    c.execute("""CREATE TABLE IF NOT EXISTS msgs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, contact TEXT, content TEXT,
        ip TEXT, ua TEXT, status TEXT DEFAULT 'pending',
        created REAL, reviewed REAL)""")
    return c


def try_submit(name, contact, content, ip, ua):
    """限速判定与插入同一写事务（BEGIN IMMEDIATE）：查窗口→插行在一个
    SQLite 写锁内完成——并发同 IP 只过一单，另一单拿 429 显式回执。
    返回 (HTTP 码, 回执 dict)。锁等待超时按 429（如实降级，不裸崩）。"""
    c = db()
    try:
        c.execute("BEGIN IMMEDIATE")
        last = c.execute(
            "SELECT MAX(created) FROM msgs WHERE ip=?", (ip,)).fetchone()[0]
        now = time.time()
        if last is not None and now - last < COOLDOWN:
            c.execute("ROLLBACK")
            return 429, {"error": "请稍后再提交"}
        c.execute(
            "INSERT INTO msgs(name,contact,content,ip,ua,status,created) "
            "VALUES(?,?,?,?,?,'pending',?)",
            (name, contact, content, ip, str(ua)[:120], now))
        c.execute("COMMIT")
    except sqlite3.OperationalError:
        try:
            c.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        return 429, {"error": "请稍后再提交"}
    finally:
        c.close()
    return 200, {"ok": True, "note": "留言已收到·审核后上墙"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/health":
            self._json(200, {"ok": True, "service": "xinka-guestbook"})
        elif p == "/api/list":
            c = db()
            rows = c.execute(
                "SELECT id,name,content,created FROM msgs WHERE status='approved' "
                "ORDER BY reviewed DESC LIMIT 50").fetchall()
            c.close()
            self._json(200, {"msgs": [
                {"id": r[0], "name": r[1], "content": r[2],
                 "date": time.strftime("%Y-%m-%d %H:%M", time.localtime(r[3]))}
                for r in rows]})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/submit":
            return self._json(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(min(n, 10000)).decode())
        except Exception:
            return self._json(400, {"error": "bad json"})

        # 蜜罐：隐藏字段被填 = 机器人
        if data.get("website"):
            return self._json(200, {"ok": True})  # 假装成功，实际丢弃

        name = str(data.get("name", "")).strip()[:50]
        contact = str(data.get("contact", "")).strip()[:100]
        content = str(data.get("content", "")).strip()
        if not content or len(content) > MAX_LEN:
            return self._json(400, {"error": "内容为空或超长"})
        if not name:
            name = "匿名"

        ip = self.headers.get("X-Real-IP", self.client_address[0])
        # 限速：同 IP 60 秒内一条——判定与插入同一写事务（X7 修刺 2026-12-03），
        # 堵 check-then-insert 竞态：并发同 IP 只过一单，另一单 429 显式回执
        code, resp = try_submit(name, contact, content, ip,
                                self.headers.get("User-Agent", ""))
        return self._json(code, resp)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


if __name__ == "__main__":
    print(f"xinka-guestbook listening :{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
