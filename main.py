from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from database import Base, engine
from routers import users, auth, books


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
