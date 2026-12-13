C00K13 BAKERY — 附件说明
========================

wordlist.txt
  本店历年用过的火漆印配方（签名密钥）候选表。
  token 的算法在里面自己看：它是 HS256 的 JWT。

建议起手式：
  1. 打开首页，F12 / curl -i 看 Set-Cookie
  2. 把 token 拆成 header.payload.signature 三段，base64url 解一下 payload
  3. GET /api/whoami 可以看到服务器是怎么理解你的 token 的
  4. GET /assets/recipe.js 里有一段主厨留言
  5. 拿到密钥后自己重签一个新 token，写进 Cookie 再访问 /admin

注意：flag 只会在 /admin 的响应里以 cookie 形式出现一次，
拿到后记得 base64url 解码并反转字符串。
