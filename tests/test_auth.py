"""JWT 鉴权相关用例。"""
import allure

from core.client import ApiClient


@allure.step("未登录访问 /pets -> 401")
def test_pets_requires_auth():
    c = ApiClient()  # 不 login
    status, body = c.list_pets()
    assert status == 401
    assert body["error"] == "unauthorized"


@allure.step("错误密码登录 -> 401")
def test_login_bad_password():
    c = ApiClient(username="admin", password="wrong")
    assert c.login() is False


@allure.step("正确登录获取 token")
def test_login_success_returns_token(client):
    # client 已在 conftest 登录
    assert client.token
    # token 形如 header.payload.signature
    assert len(client.token.split(".")) == 3


@allure.step("带 token 访问受保护接口 -> 200")
def test_pets_with_token(client):
    status, body = client.list_pets()
    assert status == 200


@allure.step("伪造 token -> 401")
def test_forged_token_rejected():
    c = ApiClient()
    c.token = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhZG1pbiJ9.forged"
    c.session.headers["Authorization"] = f"Bearer {c.token}"
    status, body = c.list_pets()
    assert status == 401
