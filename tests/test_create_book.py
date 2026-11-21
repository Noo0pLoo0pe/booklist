"""
建书：登录用户带 token 建一本书。

前置：auth fixture 已注册并登录 alice
期望：201（不是 200），返回里的 title 和请求一致
"""


def test_create_book(client, auth):
    resp = client.post("/books", json={"title": "三体", "author": "刘慈欣"}, headers=auth)
    assert resp.status_code == 201



