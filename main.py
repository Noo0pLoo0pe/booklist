from fastapi import FastAPI
from database import Base, engine
from routers import users, auth, books


Base.metadata.create_all(bind=engine)
app = FastAPI(title="booklist")


# 挂载路由: include_router
app.include_router(books.router)
app.include_router(auth.router)
app.include_router(users.router)



if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
