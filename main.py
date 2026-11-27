from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from database import Base, engine
from routers import users, auth, books


## 先看整体流程

# 1. 建数据库表 `Base.metadata.create_all(bind=engine)`
# 2. 创建 FastAPI 实例 `app`
# 3. **先注册所有接口路由**：`books`、`auth`、`users`（里面有 `/books`、`/login` 这类 API）
# 4. **最后才挂载静态文件到根 `/`**
# 5. 启动 uvicorn

# 1. 网页不能直接双击打开（`file://`），要访问 `[http://127.0.0.1:8000/](http://127.0.0.1:8000/)`，由FastAPI返回 `index.html`；页面里JS发的 `/books` 这类拿数据的请求，就是前端请求。
# 2. FastAPI按**注册先后顺序匹配路由**，匹配上就不再往下走。
# 3. `app.mount("/", StaticFiles(...))` 是范围最大的捕获器，所有 `/` 开头地址都能接住。
# ✅ 正确：先注册所有API路由，最后挂载静态。`/books` 先走接口；没有匹配的地址才去找静态文件。
# ❌ 反序：静态先接住 `/books`，跑去static目录找books文件，接口永远执行不到，报404。


Base.metadata.create_all(bind=engine)
app = FastAPI(title="booklist")


# 挂载路由: include_router
app.include_router(books.router)
app.include_router(auth.router)
app.include_router(users.router)


# ============================================================
# 前端：把 static/ 目录当网站根目录
#   - 访问 / 返回 static/index.html
#   - 必须放在所有 API 路由之后，否则会把 /books、/docs 也吃掉
#   - 同源部署，所以不需要配 CORS
# ============================================================
STATIC_DIR = Path(__file__).with_name("static")
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
