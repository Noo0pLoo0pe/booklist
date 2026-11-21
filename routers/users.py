from typing import Annotated

from fastapi import APIRouter, Depends, Path, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from database import get_db
from models import User, Book
from schemas import BookPage, UserOut, UserIn
from security import hash_password

# 1. 创建路由实例
router = APIRouter(
    prefix="/users",           # 这个文件下所有接口统一前缀 /users
    tags=["users"]               # 文档 /docs 里分组标签
)


# ============================================================
# 用户模块 接口: /users
# ============================================================
@router.post("", response_model=UserOut)
def create_user(db: Annotated[Session, Depends(get_db)], payload: UserIn):
    user = User(
        username=payload.username,
        hashed_password=hash_password(payload.password),  # 只存哈希，不存明文
    )
    db.add(user)
    db.commit()
    return user


@router.get("/{user_id}/books", response_model=BookPage)
def get_user_books(
    db: Annotated[Session, Depends(get_db)],
    user_id: Annotated[int, Path(ge=1)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"用户 id={user_id} 不存在")

    # 这里查的是"某个人的书架"，所以用 user_id 过滤，不是当前登录用户
    stmt = select(Book).where(Book.owner_id == user_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(Book.created_at.desc(), Book.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    return {"total": total, "books": rows}