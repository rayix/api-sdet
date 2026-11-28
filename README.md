# API 测开实战项目（pytest + requests 接口自动化 + petstore 靶场）

一个可运行的**后端 API 测开学习项目**：本地 petstore 靶场 + pytest 接口自动化框架，
**自带 JWT 鉴权、Allure 报告、GitHub Actions CI**。

## 目录结构
```
api-sdet/
├── .github/workflows/ci.yml     # GitHub Actions CI
├── app/
│   └── petstore_server.py       # 靶场：纯 Python stdlib REST API（含 JWT 鉴权）
├── core/
│   └── client.py                # requests 客户端封装（自动登录 + 携带 token）
├── data/
│   └── pet_cases.yaml           # 数据驱动用例（YAML）
├── tests/
│   ├── conftest.py              # 自动起停靶场 + 登录 + Allure environment
│   ├── test_pet.py              # 手写用例（正常/异常/生命周期）
│   ├── test_auth.py             # JWT 鉴权用例
│   └── test_pet_data_driven.py  # 读 YAML 参数化执行
├── config.py                    # 全局配置（BASE_URL 可用环境变量覆盖）
├── requirements.txt
└── pytest.ini
```

## 鉴权（JWT）
- 靶场新增 `POST /auth/login`，账号：`admin / admin123`、`tester / tester123`
- 返回 `{"token": "<HS256 JWT>", ...}`；`/pets*` 接口需 `Authorization: Bearer <token>`
- 客户端在 conftest 里自动登录并携带 token；未登录/伪造 token → 401
- JWT 用 Python stdlib（hmac/sha256）实现，无需额外依赖

## 快速开始

```bash
pip install -r requirements.txt          # pytest/requests/PyYAML/allure-pytest/rerunfailures/pytest-html

pytest                                    # 靶场自动起停；24 条用例全过（失败自动重试 2 次）
pytest --html=report/report.html          # 生成 pytest-html 报告（pytest.ini 已默认带上）
pytest --alluredir=report/allure          # 生成 Allure 结果（pytest.ini 已默认带上）
allure serve report/allure                # 本地查看 Allure 报告（需 allure 命令行）
```

运行后 `report/` 下会生成：
- `report/report.html` —— pytest-html 单文件报告
- `report/allure/*.json` + `environment.properties` —— Allure 原始结果

## 失败重试
- pytest 层：`pytest.ini` 里 `--reruns 2 --reruns-delay 1`（失败自动重跑 2 次，间隔 1s）
- 请求层：`core/client.py` 的 `_request` 对连接类异常自动重试（指数退避），抗 CI 抖动

## CI（GitHub Actions）—— 自动发版 Allure 到 GitHub Pages
推送 / PR 到 `main` 触发：
1. Job `api-tests`：`pip install -r requirements.txt` + `pytest --alluredir=report/allure`，上传 `allure-results`
2. Job `allure-report`：用 `allure-actions/allure-report@v2` 生成 HTML，经 `actions/deploy-pages` 发布到 **GitHub Pages**（需在仓库 Settings → Pages 选 GitHub Actions 部署源）

靶场由 conftest 在测试进程内起停，CI 无需额外服务。

## 通知（Slack / 企业微信）
测试结束后自动推送结果摘要，由 `core/notify.py` 实现。两种方式任选或都用：

- **企业微信**：在群聊「添加群机器人」获取 webhook，设置环境变量：
  ```powershell
  $env:WECOM_WEBHOOK="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=..."
  pytest
  ```
- **Slack**：Incoming Webhook 地址：
  ```powershell
  $env:SLACK_WEBHOOK="https://hooks.slack.com/services/..."
  pytest
  ```

CI 里把 `WECOM_WEBHOOK` / `SLACK_WEBHOOK` 配成仓库 Secrets 即可（ci.yml 已接好）。
推送内容示例：
```
接口自动化 ✅ 通过
- 通过: 24   - 失败: 0   - 跳过: 0   - 重试次数: 0   - 耗时: 0.65s
```
未配置 webhook 时静默跳过，不影响测试结果。

## 支持切换环境
```bash
# 默认 http://127.0.0.1:8090，可覆盖指向其他环境
$env:BASE_URL="https://xxx.example.com"   # PowerShell
pytest
```

## 覆盖的测试点
- CRUD 生命周期（建 → 查 → 改 → 删）
- 异常 / 边界：404 / 400
- 数据驱动（YAML 维护用例）
- JWT 鉴权：未登录 401、登录拿 token、伪 token 401
- 过滤查询（status/limit）

## 后续可扩展（测开进阶）
- Allure 已接入；可加失败重试、日志、附件
- token 自动刷新、签名、Mock 契约测试
- 对接真数据库做数据校验
- 性能（k6/Locust）、安全（nuclei 打靶场）
