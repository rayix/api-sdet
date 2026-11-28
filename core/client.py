"""统一的 API 客户端封装：基于 requests，集中管理 base_url / 超时 / 日志 / 鉴权。

后续可扩展：token 自动刷新、重试、埋点、契约等。
"""
import logging
import time

import requests

from config import BASE_URL, TIMEOUT

logger = logging.getLogger("petapi")


class ApiClient:
    """对靶场 REST 接口的封装，每个方法返回 (status_code, json_body)。"""

    def __init__(self, base_url: str = BASE_URL, timeout: int = TIMEOUT, username: str = "admin", password: str = "admin123"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.username = username
        self.password = password
        self.token = None

    # ---------- 鉴权 ----------
    def login(self, username: str = None, password: str = None) -> bool:
        """POST /auth/login 获取 JWT 并保存到 self.token。"""
        u = username or self.username
        p = password or self.password
        status, body = self._request("POST", "/auth/login", json={"username": u, "password": p})
        if status == 200:
            self.token = body["token"]
            self.session.headers["Authorization"] = f"Bearer {self.token}"
            return True
        self.token = None
        return False

    # ---------- 底层请求 ----------
    def _request(self, method: str, path: str, retries: int = 2, **kwargs) -> tuple:
        url = f"{self.base_url}{path}"
        kwargs.setdefault("timeout", self.timeout)
        last = None
        for attempt in range(retries + 1):
            try:
                resp = self.session.request(method, url, **kwargs)
                break
            except requests.RequestException as exc:
                last = exc
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise
        logger.info("%s %s -> %s", method, path, resp.status_code)
        try:
            body = resp.json() if resp.content else None
        except ValueError:
            body = resp.text
        return resp.status_code, body

    # ---------- 业务接口 ----------
    def list_pets(self, **params) -> tuple:
        """GET /pets, 支持 status/limit 过滤。"""
        return self._request("GET", "/pets", params=params or None)

    def get_pet(self, pet_id: int) -> tuple:
        """GET /pets/{id}"""
        return self._request("GET", f"/pets/{pet_id}")

    def create_pet(self, payload: dict) -> tuple:
        """POST /pets"""
        return self._request("POST", "/pets", json=payload)

    def update_pet(self, pet_id: int, payload: dict) -> tuple:
        """PUT /pets/{id}"""
        return self._request("PUT", f"/pets/{pet_id}", json=payload)

    def delete_pet(self, pet_id: int) -> tuple:
        """DELETE /pets/{id}"""
        return self._request("DELETE", f"/pets/{pet_id}")

    def health(self) -> tuple:
        return self._request("GET", "/health")
