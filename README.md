# Cookie — GZCTF Web 签到题

flag 只以 **cookie** 的形式下发：打开页面，按 `F12` 看 cookie，复制值交卷。

- 题目类型：`DynamicContainer`（GZCTF 动态容器，每队独立实例 + 独立 flag）
- 容器内端口：`8000`
- flag 注入：读取环境变量 `GZCTF_FLAG`（也兼容 `GZCTF_FLAG_FILE`）
- 依赖：纯 Python 标准库，无 pip 包，镜像基于 `python:3.12-alpine`
- 难度定位：签到 / 入门（认识开发者工具与 cookie）

## 解题链（剧透，选手别看 `solve/`）

1. `GET /` → 服务器在响应头里种下 `flag` cookie，值就是 flag 本身：

   ```
   Set-Cookie: flag=flag{c00k13_xxxxxxxx}; Path=/; Max-Age=86400; SameSite=Lax
   ```

   顺带还有一个 `session` 假 cookie 当烟雾弹。
2. 按 `F12` → Application（应用）→ Storage（存储）→ Cookies，或者 Console 里敲
   `document.cookie`（**故意没设 HttpOnly**，两种方式都能看到）。
3. 复制 `flag` 的值提交。

参考脚本（等价于 F12 看 cookie）：[`solve/solve.py`](solve/solve.py)

```bash
python solve/solve.py http://127.0.0.1:8000
# [3] flag cookie  : flag{c00k13_xxxxxxxx}
# [4] FLAG         : flag{c00k13_xxxxxxxx}
```

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 首页：种 `flag` cookie（+ 一个 `session` 假 cookie） |
| GET | `/robots.txt` | 只写了一条无关的 `/staff`，凑个像真站的样子 |
| GET | `/healthz` | 健康检查 |

页面正文里**不出现** flag，只提示去开发者工具里找会员卡。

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

CI 里带一个 smoke job：拉公开镜像 → 注入 `flag{ci_smoke_ok}` → 跑 `solve/solve.py` 断言
cookie 里就是这个 flag，并断言页面正文没有泄露。

## 部署到 GZCTF

1. 确认镜像可被拉取（本仓库的 GHCR 包已设为 public，匿名可拉）。
   若要保持私有，可在 GZCTF `appsettings.json` 配 registry 凭据：

   ```json
   "ContainerProvider": {
     "DockerConfig": {
       "Registries": {
         "ghcr.io": { "UserName": "dez-eng", "Password": "ghp_xxx" }
       }
     }
   }
   ```

2. 后台 → 比赛 → 题目 → 新建 `DynamicContainer`，或者导入本仓库根目录的 `challenge.yml`：

   ```yaml
   name: "Cookie"
   type: "DynamicContainer"
   container:
     containerImage: "ghcr.io/dez-eng/gzctf-cookie:latest"
     flagTemplate: "flag{c00k13_[TEAM_HASH]}"
     exposePort: 8000
     memoryLimit: 128
     cpuCount: 5      # GZCTF 里 10 = 1 核，5 = 0.5 核
     storageLimit: 64
   ```

3. `flagTemplate` 的 `[TEAM_HASH]` 由 GZCTF 按队伍替换后通过 `GZCTF_FLAG` 注入容器，
   所以镜像里不硬编码 flag。
4. 平台若开启 `PortMappingType: PlatformProxy`，记得把 `PublicEntry` 配上。
5. 没有 registry 可用时，用 [`challenge.local-build.yml`](challenge.local-build.yml)
   （`containerImage: "./Dockerfile"`）让 GZCTF 在宿主机上本地构建。

## 出题注意

- 分值建议 100（签到题），`minScoreRate` 可以设 0.25 让动态计分生效；
- 不要把 cookie 设成 `HttpOnly`，否则 Console 里 `document.cookie` 看不到，只剩 Application 面板；
- 想改 cookie 名：`COOKIE_NAME` 环境变量（默认 `flag`）。
