from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


# 项目写法 1 :
engine = create_engine(
    "sqlite:///./booklist.db",
    echo=True,
    connect_args={"check_same_thread": False},
)

# 项目写法 2 :
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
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

