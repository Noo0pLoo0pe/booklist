"""
局部更新：PATCH 只传 status，其他字段必须一字不动。

前置：auth = alice 已登录；每条测试前表是空的，所以要自己先建一本
步骤：建书拿 id → PATCH {"status": "读完"}
期望：200；status 变了；title / author 没被清空（证明 exclude_unset 生效）
"""


def test_patch_one_field(client, auth):

    # 1. 准备：表是空的，先建一本，从响应里拿 id
    created = client.post("/books", json={"title": "活着", "author": "余华"}, headers=auth)
    book_id = created.json()["id"]  # 响应里的字段名是 id，book_id 只是本地变量名

    # 2. 动作：只改 status
    resp = client.patch(f"/books/{book_id}", json={"status": "读完"}, headers=auth)

    # 3. 断言：改成功了，而且别的没动， 为什么写 4 条呢？  就是看看别的有没有改变，验证一下。
    # 也就是证明 assert 就是验证别的字段的状态变化
    assert resp.status_code == 200
    assert resp.json()["status"] == "读完"
    assert resp.json()["title"] == "活着"
    assert resp.json()["author"] == "余华"

