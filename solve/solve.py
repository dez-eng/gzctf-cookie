#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reference solve for C00K13 BAKERY.

    python solve.py http://127.0.0.1:8000

这就是「F12 看 cookie」的脚本版：
  1. GET /                 —— 店员把会员卡写进浏览器（Set-Cookie）
  2. 取出 flag cookie 的值   —— 等价于开发者工具里 Application → Cookies
  3. 直接拿它交卷
"""
import re
import sys
import urllib.request


def main(base: str) -> int:
    base = base.rstrip("/")
    req = urllib.request.Request(base + "/", headers={"User-Agent": "solve/2.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        status = resp.status
        body = resp.read().decode("utf-8", "replace")
        raw_headers = resp.headers.get_all("Set-Cookie") or []

    print("[1] GET /        : HTTP %d" % status)
    print("[2] Set-Cookie   : %d 个" % len(raw_headers))

    flag_cookie = None
    for header in raw_headers:
        if header.lower().startswith("flag="):
            flag_cookie = header.split(";", 1)[0].split("=", 1)[1].strip('"')
    if flag_cookie is None:
        print("    [-] 响应里没有 flag cookie")
        return 1

    print("[3] flag cookie  : %s" % flag_cookie)
    if re.search(r"flag\{.+\}", flag_cookie):
        print("[4] FLAG         : %s" % flag_cookie)
    else:
        print("[4] FLAG         : %s  (值本身就是要提交的内容)" % flag_cookie)

    if "flag{" in body:
        print("[!] 注意：页面正文里也出现了 flag，检查一下题面是否泄露")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"))
