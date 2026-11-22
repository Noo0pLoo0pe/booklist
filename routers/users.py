from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import UserIn, UserOut
from security import hash_password

router = APIRouter(
    prefix="/users",
    tags=["users"],
)


@router.post("", response_model=UserOut, status_code=201)
def create_user(db: Annotated[Session, Depends(get_db)], payload: UserIn):
    """注册：密码只存哈希；用户名重复返回 409。"""
    user = User(
        username=payload.username,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # username 有唯一约束，撞了会抛 IntegrityError，不接就是 500
        db.rollback()
        raise HTTPException(status_code=409, detail="用户名已存在")
    return user
