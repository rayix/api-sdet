"""pytest 共享夹具：自动启动 petstore 靶场 + 提供 API 客户端。

靶场服务通过 in-process autouse fixture 启动/关闭，无需单独开进程，
在 CI / 受限环境下更稳健。
"""
import logging
import os
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

from app.petstore_server import HOST, PORT, Handler
from core.client import ApiClient
from core.notify import send_summary

_SESSION_START = time.time()


def pytest_sessionfinish(session, exitstatus):
    """为 Allure 生成 environment.properties（写入 report/allure）。"""
    alluredir = "report/allure"
    os.makedirs(alluredir, exist_ok=True)
    with open(os.path.join(alluredir, "environment.properties"), "w", encoding="utf-8") as f:
        f.write("Browser=None\n")
        f.write("Python=3.14\n")
        f.write("Framework=pytest+requests\n")
        f.write("Target=petstore-mock\n")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """测试结束后推送结果到 Slack / 企微（需配置 webhook 环境变量）。"""
    stats = terminalreporter.stats
    passed = len(stats.get("passed", []))
    failed = len(stats.get("failed", []))
    skipped = len(stats.get("skipped", []))
    reruns = len(stats.get("rerun", []))
    duration = time.time() - _SESSION_START
    try:
        send_summary(passed=passed, failed=failed, skipped=skipped, reruns=reruns, duration=duration)
    except Exception as exc:  # noqa: BLE001  通知失败不影响测试结果
        logging.getLogger("notify").warning("通知发送失败(忽略): %s", exc)


@pytest.fixture(scope="session", autouse=True)
def start_server():
    """会话级夹具：开始前启动靶场，结束后关闭。"""
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logging.getLogger("petstore").info("靶场已启动 http://%s:%s", HOST, PORT)
    yield
    server.shutdown()
    thread.join(timeout=3)


@pytest.fixture(scope="session")
def client():
    logging.basicConfig(level=logging.INFO)
    c = ApiClient()
    assert c.login(), "靶场登录失败，请检查服务/账号"
    return c
