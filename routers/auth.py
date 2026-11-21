from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import TokenOut, UserIn, UserOut
from security import create_access_token, verify_password, get_current_user

# 1. 创建路由实例
router = APIRouter(
    prefix="/auth",           # 认证相关接口的统一前缀  /auth
    tags=["auth"]               # 认证相关接口的标签  "Authentication"
)


# ============================================================
# 认证：登录 / 我是谁
# ============================================================
@router.post("/login", response_model=TokenOut)
def login(
        db: Annotated[Session,
        Depends(get_db)],
        payload: UserIn
):
    user = db.scalar(select(User).where(User.username == payload.username))

    # 用户不存在和密码错误必须返回同一句话，否则能被用来探测账号是否存在
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(get_current_user)]):
    return user
