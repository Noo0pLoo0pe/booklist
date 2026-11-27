import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# ============================================================
# 连接串从 .env 读，不写死在代码里
#   换库（SQLite ↔ PostgreSQL）只改 .env 一行，代码不用动
# ============================================================
load_dotenv(Path(__file__).with_name(".env"))

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "缺少 DATABASE_URL。在 .env 里加一行：\n"
        "DATABASE_URL=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/postgres"
    )

# 项目写法：engine 一个进程只建一次
#   echo=True       把执行的 SQL 打到控制台，学 SQL 阶段保留
#   pool_pre_ping   借连接前先 ping 一下，防止拿到断掉的连接
engine = create_engine(
    DATABASE_URL,
    echo=True,
    pool_pre_ping=True,
)

# 会话工厂，不是会话
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ORM 基类
class Base(DeclarativeBase):
    pass
