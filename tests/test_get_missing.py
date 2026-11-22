"""查不存在的书：表里没有 id=999 的记录，应返回 404。

前置：auth（alice 已登录）—— 详情接口现在要求登录，且只能看自己的书
期望：404，而不是 200、401 或 500
"""


def test_get_missing(client, auth):
    resp = client.get("/books/999", headers=auth)
    assert resp.status_code == 404
