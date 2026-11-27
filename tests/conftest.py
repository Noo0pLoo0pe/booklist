import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

from database import Base, get_db
from main import app

# 改成：测试专用库 booklist_test，每个测试前后建表/删表
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("缺少 TEST_DATABASE_URL，在 .env 里加上测试库连接串")

engine = create_engine(
    TEST_DATABASE_URL,
    echo=True,
    pool_pre_ping=True,
    connect_args={"options": "-c timezone=UTC"},
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(autouse=True)
def _fresh_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# `app.dependency_overrides` 是 FastAPI **依赖覆盖**，专门给测试用：把真实的 `get_db` 依赖，替换成测试版的 `_override_get_db`。
# - 左边 key：原来的依赖函数 `get_db`（业务代码里用来拿数据库会话，连真实库）
# - 右边 value：替换函数 `_override_get_db`（测试用，一般返回**测试数据库的 session**
app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth(client):
    client.post("/users", json={"username": "alice", "password": "12345678"})
    r = client.post("/auth/login", json={"username": "alice", "password": "12345678"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}