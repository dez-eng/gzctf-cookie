#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
C00K13 BAKERY — a cookie-themed CTF web challenge.

Intended route:
  1. GET /            -> server hands you a HS256 JWT in the `token` cookie
  2. recover the key  -> house recipe: shop name + membership id  => "c00k13"
  3. forge a JWT      -> {"user":"admin","role":"admin","bakery_id":13}
  4. GET /admin       -> server plants the flag into your `flag` cookie
  5. decode it        -> base64url decode, then reverse the string

Pure standard library. No pip deps, no framework, tiny image.
"""
import base64
import hashlib
import hmac
import json
import os
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
SECRET = os.environ.get("COOKIE_JWT_SECRET", "c00k13").encode()
BAKERY_ID = int(os.environ.get("BAKERY_ID", "13"))
SHOP = "C00K13"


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


# --------------------------------------------------------------------------- #
# JWT (HS256) — implemented by hand so the image needs nothing but stdlib
# --------------------------------------------------------------------------- #
def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def b64d(text: str) -> bytes:
    text = text.strip()
    text += "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text.encode())


def jwt_sign(message: bytes) -> str:
    return b64e(hmac.new(SECRET, message, hashlib.sha256).digest())


def jwt_encode(payload: dict) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    head = b64e(json.dumps(header, separators=(",", ":"), sort_keys=True).encode())
    body = b64e(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    return "%s.%s.%s" % (head, body, jwt_sign(("%s.%s" % (head, body)).encode()))


def jwt_decode(token: str):
    """Return (payload, error_reason). Payload is None when the token is not trusted."""
    if not token or token.count(".") != 2:
        return None, "malformed"
    head, body, sig = token.split(".")
    try:
        header = json.loads(b64d(head))
        if header.get("alg") != "HS256":
            return None, "unsupported alg"
        if not hmac.compare_digest(jwt_sign(("%s.%s" % (head, body)).encode()), sig):
            return None, "bad signature"
        payload = json.loads(b64d(body))
        if not isinstance(payload, dict):
            return None, "bad payload"
        return payload, None
    except Exception:
        return None, "malformed"


def flag_cookie_value() -> str:
    """The flag never sits in the cookie in plaintext: reversed, then base64url."""
    return b64e(FLAG[::-1].encode())


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #
BASE_CSS = """
:root{--bg:#120d0b;--card:#1e1613;--line:#3a2a22;--ink:#f3e7dc;--muted:#a9907f;
--gold:#e8b06a;--hot:#ff7a45}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 50% -10%,#2a1c15,#120d0b 60%);
color:var(--ink);font:15px/1.65 ui-sans-serif,system-ui,"Segoe UI",Roboto,"Helvetica Neue",Arial,
"PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh}
.wrap{max-width:820px;margin:0 auto;padding:56px 22px 80px}
.brand{letter-spacing:.42em;font-size:12px;color:var(--gold);text-transform:uppercase}
h1{font-size:40px;margin:10px 0 6px;line-height:1.15}
h1 span{color:var(--hot)}
.sub{color:var(--muted);margin:0 0 32px}
.card{background:linear-gradient(180deg,#211813,#1a1310);border:1px solid var(--line);
border-radius:14px;padding:22px;margin:0 0 18px}
.card h2{margin:0 0 12px;font-size:16px;letter-spacing:.08em;color:var(--gold);text-transform:uppercase}
dl{display:grid;grid-template-columns:150px 1fr;gap:8px 14px;margin:0}
dt{color:var(--muted)}dd{margin:0;word-break:break-all;font-family:ui-monospace,Consolas,monospace}
pre{background:#0f0a09;border:1px solid var(--line);border-radius:10px;padding:14px;
overflow:auto;font:13px/1.55 ui-monospace,Consolas,monospace;color:#e5d5c6}
code{font-family:ui-monospace,Consolas,monospace;color:var(--gold)}
a{color:var(--gold)}a:hover{color:var(--hot)}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;border:1px solid var(--line);
font-size:12px;color:var(--muted)}.badge.ok{color:#8ee28e;border-color:#2c4a2c}
.badge.bad{color:#ff8a6a;border-color:#54241a}
.foot{margin-top:34px;color:#6d5a4d;font-size:12px;text-align:center}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid var(--line);
padding:7px 6px;text-align:left;font-size:14px}th{color:var(--muted);font-weight:500}
"""


def page(title: str, body: str) -> bytes:
    doc = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · C00K13 BAKERY</title><style>%s</style></head>
<body><div class="wrap">
<div class="brand">C00K13 BAKERY · est. 2013</div>
%s
<div class="foot">本店只收 cookie，不收现金。 · powered by 一个手写的 HS256</div>
</div></body></html>""" % (title, BASE_CSS, body)
    return doc.encode("utf-8")


def home_html(session: dict, token_ok: bool) -> bytes:
    role = session.get("role", "-")
    return page(
        "首页",
        """
<h1>新鲜出炉的<span>签名</span>饼干</h1>
<p class="sub">每块饼干都有本店的火漆印。可惜火漆印的配方，主厨一直懒得换。</p>

<div class="card">
  <h2>会员卡</h2>
  <dl>
    <dt>shop</dt><dd>%s</dd>
    <dt>bakery_id</dt><dd>%d</dd>
    <dt>你的身份</dt><dd>%s</dd>
  </dl>
</div>

<div class="card">
  <h2>员工通道</h2>
  <p>仓库门就在 <code>/admin</code>。门锁只认本店签发的 token，并且</p>
  <pre>role       == "admin"
bakery_id  == %d</pre>
  <p>你的 token 在 cookie <code>token</code> 里，自己看：</p>
  <pre>%s</pre>
</div>

<div class="card">
  <h2>配方（残页）</h2>
  <p>前台脚本里还留着一段注释，讲当年怎么调火漆印的。自己翻：<code>/assets/recipe.js</code></p>
</div>
""" % (SHOP, BAKERY_ID, role, BAKERY_ID, token_ok and "已签发 ✓" or "缺失"),
    )


def admin_ok_html(token: str) -> bytes:
    return page(
        "仓库",
        """
<h1>欢迎回来，<span>主厨</span></h1>
<p class="sub">门开了。按老规矩，flag 不会直接印在页面上——它被塞进了你的饼干罐。</p>

<div class="card">
  <h2>flag</h2>
  <p>看看 cookie <code>flag</code> 里现在装了什么。装进去之前做了两步处理：</p>
  <pre>1. 把 flag 字符串整体反转
2. 再做 base64url 编码（去掉尾部 = 填充）</pre>
  <p>反向解一次就出来了。别急着关页面，cookie 就在响应头里。</p>
</div>

<div class="card">
  <h2>你的 token</h2>
  <pre>%s</pre>
</div>
""" % token,
    )


def denied_html(code: int, reason: str, token: str) -> bytes:
    return page(
        "拒绝",
        """
<h1>%d · 门没开</h1>
<p class="sub">%s</p>
<div class="card">
  <h2>当前 token</h2>
  <pre>%s</pre>
  <p>签名不对说明 token 不是本店烤的；签名对但身份不对，说明你还没把自己写成员工。</p>
</div>
""" % (code, reason, token or "(无)"),
    )


RECIPE_JS = """// assets/recipe.js -- legacy kitchen script, kept for the 2013 anniversary page
//
// 主厨留言：
//   火漆印（签名密钥）当年是"店名 + 会员编号"拼出来的，
//   全小写、不加分隔符。店名就是招牌上的字样，会员编号印在会员卡上。
//   后来换过一次配方，但仓库门的校验一直没跟着改。
//
// TODO(chef): rotate the signing key before the festival. seriously.
document.addEventListener('DOMContentLoaded', function () {
  var el = document.querySelector('.brand');
  if (el) el.title = 'freshly baked, signed with the house recipe';
});
""".encode("utf-8")


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "C00K13/1.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    # ---- helpers ---------------------------------------------------------
    def cookies(self):
        raw = self.headers.get("Cookie", "")
        jar = SimpleCookie()
        try:
            jar.load(raw)
        except Exception:
            pass
        return {k: m.value for k, m in jar.items()}

    def _send(self, code, body, ctype="text/html; charset=utf-8", set_cookies=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for cookie in set_cookies or []:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def token_cookie(self, token):
        return "token=%s; Path=/; Max-Age=86400; SameSite=Lax" % token

    def issue_guest(self):
        payload = {
            "user": "guest",
            "role": "guest",
            "bakery_id": None,
            "iat": int(time.time()),
        }
        return jwt_encode(payload)

    def current_token(self):
        token = self.cookies().get("token", "")
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
        return token

    # ---- routes ----------------------------------------------------------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        token = self.current_token()

        if path == "/":
            payload, err = jwt_decode(token)
            extra = []
            if err:
                token = self.issue_guest()
                payload, err = jwt_decode(token)
                extra.append(self.token_cookie(token))
            self._send(200, home_html(payload or {}, err is None), set_cookies=extra)
            return

        if path == "/assets/recipe.js":
            self._send(200, RECIPE_JS, ctype="application/javascript; charset=utf-8")
            return

        if path == "/robots.txt":
            body = b"User-agent: *\nDisallow: /admin\nDisallow: /staff\n"
            self._send(200, body, ctype="text/plain; charset=utf-8")
            return

        if path == "/healthz":
            self._send(200, b'{"ok":true}', ctype="application/json")
            return

        if path == "/api/whoami":
            payload, err = jwt_decode(token)
            data = {
                "token": token,
                "trusted": err is None,
                "reason": err,
                "payload": payload,
                "required_for_admin": {"role": "admin", "bakery_id": BAKERY_ID},
            }
            body = json.dumps(data, ensure_ascii=False, indent=2).encode()
            self._send(200, body, ctype="application/json; charset=utf-8")
            return

        if path == "/admin":
            if not token:
                self._send(401, denied_html(401, "没有 token。先去首页领一块饼干。", token))
                return
            payload, err = jwt_decode(token)
            if err:
                self._send(401, denied_html(401, "签名校验失败：%s。" % err, token))
                return
            if payload.get("role") != "admin":
                self._send(403, denied_html(403, "身份不对：需要 role=admin。", token))
                return
            if payload.get("bakery_id") != BAKERY_ID:
                self._send(403, denied_html(403, "会员编号不对：需要 bakery_id=%d。" % BAKERY_ID, token))
                return
            cookie = "flag=%s; Path=/; Max-Age=3600; SameSite=Lax" % flag_cookie_value()
            self._send(200, admin_ok_html(token), set_cookies=[cookie])
            return

        self._send(404, page("404", "<h1>404</h1><p class='sub'>这块饼干不存在。</p>"))

    def log_message(self, fmt, *args):  # keep container logs quiet-ish
        print("[%s] %s" % (self.address_string(), fmt % args), flush=True)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    print("C00K13 BAKERY listening on 0.0.0.0:%d (flag length=%d)" % (PORT, len(FLAG)), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
