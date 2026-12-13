# Cookie — GZCTF Web 题目

一个以 **cookie + JWT** 为主题的 Web 题：flag 只会以 cookie 的形式下发。

- 题目类型：`DynamicContainer`（GZCTF 动态容器，每队独立实例 + 独立 flag）
- 容器内端口：`8000`
- flag 注入：读取环境变量 `GZCTF_FLAG`（也兼容 `GZCTF_FLAG_FILE`）
- 依赖：纯 Python 标准库，无 pip 包，镜像基于 `python:3.12-alpine`

## 解题链（剧透，选手别看 `solve/`）

1. `GET /` → 服务器种下 `token` cookie，内容是 HS256 JWT：
   ```json
   {"user":"guest","role":"guest","bakery_id":null,"iat":...}
   ```
2. 首页会员卡给了 `bakery_id = 13`，招牌是 `C00K13`；`/assets/recipe.js` 里的主厨留言说密钥
   = 「店名小写 + 会员编号」→ `c00k13`（`dist/wordlist.txt` 也能爆破出来）。
3. 用 `c00k13` 重签 payload：
   ```json
   {"user":"admin","role":"admin","bakery_id":13}
   ```
   写回 `Cookie: token=...`，访问 `/admin`。
4. `/admin` 通过校验后在响应头里种下 `flag` cookie，值为
   `base64url(reverse(flag))`；解一次即得 flag。

参考利用脚本：[`solve/solve.py`](solve/solve.py)

```bash
python solve/solve.py http://127.0.0.1:8000
# [5] FLAG        : flag{...}
```

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 首页，签发 guest JWT |
| GET | `/admin` | 需要 `role=admin` + `bakery_id=13`，成功则下发 `flag` cookie |
| GET | `/api/whoami` | 回显 token 的解析结果与所需 claim |
| GET | `/assets/recipe.js` | 前端脚本，注释里有密钥配方提示 |
| GET | `/robots.txt` | 泄露 `/admin` |
| GET | `/healthz` | 健康检查 |

## 本地跑

```bash
python app.py                       # 默认 8000，flag 为本地占位值
GZCTF_FLAG='flag{demo}' python app.py
```

```bash
docker build -t cookie:local .
docker run --rm -p 8000:8000 -e GZCTF_FLAG='flag{demo}' cookie:local
```

## 镜像

GitHub Actions（[`.github/workflows/build.yml`](.github/workflows/build.yml)）在 push 到 `main`
后构建并推送到 GHCR 的多架构镜像（amd64 + arm64）：

```
ghcr.io/dez-eng/gzctf-cookie:latest
```

## 部署到 GZCTF

1. 确认镜像可被拉取：
   - 公开包：GitHub → Packages → `gzctf-cookie` → Package settings → Change visibility → Public；
   - 或者保持私有，在 GZCTF `appsettings.json` 里配 registry 凭据：
     ```json
     "ContainerProvider": {
       "DockerConfig": {
         "Registries": {
           "ghcr.io": { "UserName": "dez-eng", "Password": "ghp_xxx" }
         }
       }
     }
     ```
2. 后台 → 比赛 → 题目 → 导入题目包（把本仓库打成 zip，或直接上传 `challenge.yml` + `dist/`）。
   等价的 `challenge.yml` 已在本仓库根目录：
   ```yaml
   name: "Cookie"
   type: "DynamicContainer"
   container:
     containerImage: "ghcr.io/dez-eng/gzctf-cookie:latest"
     flagTemplate: "flag{c00k13_[TEAM_HASH]}"
     exposePort: 8000
     memoryLimit: 128
     cpuCount: 1
     storageLimit: 64
   provide: "./dist"
   ```
3. `flagTemplate` 的 `[TEAM_HASH]` 由 GZCTF 按队伍替换后通过 `GZCTF_FLAG` 注入容器，
   所以千万不要在镜像里硬编码 flag。
4. 平台若开启 `PortMappingType: PlatformProxy`，记得把 `PublicEntry` 配上，选手才能拿到访问地址。

## 出题注意

- 不要给 `/admin` 加“签名正确就给 flag”的旁路，flag 只应从 `GZCTF_FLAG` 读；
- 若想换成静态题目：把 `type` 改成 `StaticContainer`，去掉 `flagTemplate`，加 `flags: [...]`；
- 想换密钥：改 `COOKIE_JWT_SECRET` 环境变量即可（默认 `c00k13`）。
