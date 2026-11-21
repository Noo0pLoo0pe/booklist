"""越权：alice 建的书，bob 不能改。

前置：auth = alice 已登录；login_bob = bob 已注册并登录
步骤：alice 建一本 → 拿到 id → bob 用 PATCH 改这本书
期望：403（不是 200，也不是 401）
"""
import pytest

# fixture 默认是 function 作用域：同一个测试函数里多次用到 login_bob，也只注册一次。
# 但 _fresh_tables 每个测试后都会删表，所以下一个测试里 bob 会重新注册，不会冲突。
@pytest.fixture
def login_bob(client):
    # 注册bob
    client.post("/users",json={"username": "bob", "password": "123456789"})
    # 登录bob
    resp = client.post("/auth/login", json={"username": "bob", "password": "123456789"})
    # 返回bob 的 token
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}

def test_others_users_book(client, auth, login_bob):
    # 用 alice 建一本
    created = client.post("/books", json={"title": "活着", "author": "余华"}, headers=auth)

    book_id = created.json()["id"]  # 响应里的字段名是 id，book_id 只是本地变量名

    # 用 bob 改 alice 的书
    resp = client.patch(f"/books/{book_id}", json={"title": "活着", "author": "余华"}, headers=login_bob)
    assert resp.status_code == 403



