"""
查不存在的书：表里没有 id=999 的记录，应返回 404。

前置：不用登录（GET /books/{id} 是公开接口）
期望：404，而不是 200 + null
"""


def test_get_missing(client):
    resp = client.get("/books/999" )
    assert resp.status_code == 404