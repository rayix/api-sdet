"""手写的接口用例：覆盖正常 / 异常 / 生命周期场景。"""
import allure


@allure.step("健康检查")
def test_health(client):
    status, body = client.health()
    assert status == 200
    assert body["status"] == "ok"


@allure.step("查询宠物列表")
def test_list_pets(client):
    status, body = client.list_pets()
    assert status == 200
    assert isinstance(body["items"], list)
    assert body["total"] >= 3


@allure.step("按状态过滤查询宠物")
def test_list_pets_by_status(client):
    status, body = client.list_pets(status="sold")
    assert status == 200
    assert all(p["status"] == "sold" for p in body["items"])


@allure.step("查询存在的 pet id=1")
def test_get_pet_found(client):
    status, body = client.get_pet(1)
    assert status == 200
    assert body["name"] == "doggie"


@allure.step("查询不存在的 pet -> 404")
def test_get_pet_not_found(client):
    status, body = client.get_pet(99999)
    assert status == 404
    assert body["error"] == "not_found"


@allure.step("创建 pet 成功")
def test_create_pet_success(client):
    status, body = client.create_pet({"name": "panda", "status": "available"})
    assert status == 201
    assert body["name"] == "panda"
    assert isinstance(body["id"], int)

    # 新建后能查到
    status, found = client.get_pet(body["id"])
    assert status == 200
    assert found["name"] == "panda"


@allure.step("创建 pet 缺 name -> 400")
def test_create_pet_missing_name(client):
    status, body = client.create_pet({"status": "available"})
    assert status == 400
    assert body["error"] == "bad_request"


@allure.step("创建 pet 非法 status -> 400")
def test_create_pet_invalid_status(client):
    status, _ = client.create_pet({"name": "frog", "status": "flying"})
    assert status == 400


@allure.step("更新 pet 状态")
def test_update_pet(client):
    status, body = client.update_pet(1, {"status": "sold"})
    assert status == 200
    assert body["status"] == "sold"


@allure.step("删除 pet（先建后删）")
def test_delete_pet(client):
    # 先创建一个，再删除，避免破坏初始数据
    status, created = client.create_pet({"name": "temp", "status": "pending"})
    assert status == 201
    status, _ = client.delete_pet(created["id"])
    assert status == 204
    # 删除后再查应为 404
    status, _ = client.get_pet(created["id"])
    assert status == 404


@allure.step("删除不存在的 pet -> 404")
def test_delete_pet_not_found(client):
    status, _ = client.delete_pet(99999)
    assert status == 404
