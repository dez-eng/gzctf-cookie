#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
C00K13 BAKERY — 一块 cookie 就是全部剧情。

预期路线（签到题）：
  1. GET /               -> 店员把会员卡贴进浏览器：Set-Cookie: flag=<FLAG>
  2. F12 打开开发者工具    -> Application / Storage → Cookies，或 Console 里敲 document.cookie
  3. 复制 cookie 里的值    -> 就是 flag

纯标准库，没有 pip 依赖，镜像很小。
"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
COOKIE_NAME = os.environ.get("COOKIE_NAME", "flag")
COOKIE_MAX_AGE = int(os.environ.get("COOKIE_MAX_AGE", "86400"))


def load_flag() -> str:
    flag = os.environ.get("GZCTF_FLAG")
    if flag and flag.strip():
        return flag.strip()
    path = os.environ.get("GZCTF_FLAG_FILE")
    if path:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = fh.read().strip()
            if data:
                return data
        except OSError:
            pass
    return "flag{l0c4l_t3st_c00k13_bakery}"


FLAG = load_flag()

CSS = """
:root{--bg:#120d0b;--card:#1e1613;--line:#3a2a22;--ink:#f3e7dc;--muted:#a9907f;
--gold:#e8b06a;--hot:#ff7a45}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 50% -10%,#2a1c15,#120d0b 60%);
color:var(--ink);font:15px/1.65 ui-sans-serif,system-ui,"Segoe UI",Roboto,Arial,
"PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh}
.wrap{max-width:780px;margin:0 auto;padding:56px 22px 80px}
.brand{letter-spacing:.42em;font-size:12px;color:var(--gold);text-transform:uppercase}
h1{font-size:40px;margin:10px 0 6px;line-height:1.15}
h1 span{color:var(--hot)}
.sub{color:var(--muted);margin:0 0 30px}
.card{background:linear-gradient(180deg,#211813,#1a1310);border:1px solid var(--line);
border-radius:14px;padding:22px;margin:0 0 18px}
.card h2{margin:0 0 12px;font-size:15px;letter-spacing:.08em;color:var(--gold);text-transform:uppercase}
dl{display:grid;grid-template-columns:120px 1fr;gap:8px 14px;margin:0}
dt{color:var(--muted)}dd{margin:0;font-family:ui-monospace,Consolas,monospace}
pre{background:#0f0a09;border:1px solid var(--line);border-radius:10px;padding:14px;
overflow:auto;font:13px/1.55 ui-monospace,Consolas,monospace;color:#e5d5c6}
code{font-family:ui-monospace,Consolas,monospace;color:var(--gold)}
.foot{margin-top:32px;color:#6d5a4d;font-size:12px;text-align:center}
"""


def page(title: str, body: str) -> bytes:
    doc = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · C00K13 BAKERY</title><style>%s</style></head>
<body><div class="wrap">
<div class="brand">C00K13 BAKERY · est. 2013</div>
%s
<div class="foot">本店只收 cookie，不收现金。</div>
</div></body></html>""" % (title, CSS, body)
    return doc.encode("utf-8")


HOME = """
<h1>新鲜出炉的<span>会员卡</span></h1>
<p class="sub">本店不发纸质卡。你一进门，卡片就已经贴在你的浏览器上了。</p>

<div class="card">
  <h2>会员卡</h2>
  <dl>
    <dt>姓名</dt><dd>guest</dd>
    <dt>编号</dt><dd>13</dd>
    <dt>招牌</dt><dd>C00K13</dd>
  </dl>
</div>

<div class="card">
  <h2>找卡的方法</h2>
  <p>卡片不在页面上，它跟着每次请求来回跑。按 <code>F12</code> 打开开发者工具：</p>
  <pre>Application（应用） → Storage（存储） → Cookies → 本站</pre>
  <p>或者在 Console（控制台）里直接问一句：</p>
  <pre>document.cookie</pre>
  <p>会员卡上印着一串暗号，拿去交卷就行。</p>
</div>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "C00K13/2.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def _send(self, code, body, ctype="text/html; charset=utf-8", set_cookies=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for header in set_cookies or []:
            self.send_header("Set-Cookie", header)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    @staticmethod
    def _cookie(name: str, value: str, max_age: int) -> str:
        # 手写 Set-Cookie：SimpleCookie 在 3.12 会给 {} 加引号，
        # 浏览器连引号一起存，选手复制出来就多两个引号。
        # flag{...} 的字符集本身是合法 cookie-octet，直接原样写。
        if any(ch in value for ch in ';, "\\') or any(
            ord(ch) < 0x21 or ord(ch) > 0x7E for ch in value
        ):
            raise ValueError("cookie value contains characters that need quoting")
        # 故意不设 HttpOnly：开发者工具里 document.cookie 也能看到
        return "%s=%s; Path=/; Max-Age=%d; SameSite=Lax" % (name, value, max_age)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if len(path) > 1:
            path = path.rstrip("/") or "/"

        if path == "/":
            cookies = [
                self._cookie(COOKIE_NAME, FLAG, COOKIE_MAX_AGE),
                self._cookie("session", "Z3Vlc3Q6MTM", COOKIE_MAX_AGE),
            ]
            self._send(200, page("首页", HOME), set_cookies=cookies)
            return

        if path == "/healthz":
            self._send(200, b'{"ok":true}', ctype="application/json")
            return

        if path == "/robots.txt":
            self._send(
                200,
                b"User-agent: *\nDisallow: /staff\n",
                ctype="text/plain; charset=utf-8",
            )
            return

        self._send(404, page("404", "<h1>404</h1><p class='sub'>这块饼干不存在。</p>"))

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.address_string(), fmt % args), flush=True)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    print("C00K13 BAKERY listening on 0.0.0.0:%d (flag length=%d)" % (PORT, len(FLAG)), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
