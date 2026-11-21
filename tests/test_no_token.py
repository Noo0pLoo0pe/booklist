
"""
这是 "没登录不能建书" 的测试——验证鉴权真的拦住了。

请求：POST /books，body 正常，但头里没有 Authorization
   ↓
create_book 的参数有 user: Depends(get_current_user)
   ↓
get_current_user 第一句：if not authorization → 401
   ↓
路由函数根本没执行，书也没建

"""

def test_no_token(client):
    resp = client.post("/books", json={"title": "x", "author": "y"})
    assert resp.status_code == 401