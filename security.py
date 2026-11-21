# pwdlib 是专门做密码哈希的库，导入它的核心类，
# 不用自己手写 argon2/bcrypt 加盐逻辑。pwdlib 是专门做密码哈希的库，导入它的核心类，不用自己手写 argon2/bcrypt 加盐逻辑。
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

import jwt
from dotenv import load_dotenv
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from database import get_db
from models import User



# ============================================================
# 密钥从 .env 读，不写死在代码里
#   1. load_dotenv() 把 .env 里的键值对塞进环境变量
#   2. os.getenv() 再取出来
#   3. 取不到就直接报错 —— 宁可起不来，也不要带着默认密钥上线
# ============================================================
# 加载环境变量
load_dotenv(Path(__file__).with_name(".env"))

# 密钥
SECRET_KEY = os.getenv("SECRET_KEY")
# 算法
ALGORITHM = os.getenv("ALGORITHM", "HS256")
# 过期时间
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# 如果没有密钥就报错

if not SECRET_KEY or not ALGORITHM or not ACCESS_TOKEN_EXPIRE_MINUTES:
    raise RuntimeError(
        "缺少必要的环境变量：把 .env.example 复制成 .env，"
        '再执行 python -c "import secrets; print(secrets.token_hex(32))" 填进去'
    )


# 创建一个密码哈希器对象
password_hasher = PasswordHash.recommended()

# 创建一个 HTTPBearer 实例，用于从请求头中提取凭证。
bearer_scheme = HTTPBearer(auto_error=False)  # 凭证缺失时别自己抛错，留给我们自己返回 401（默认会抛 403，文案也不对）。

# 定义一个函数，用于将明文密码哈希成密文密码。
# `raw` = raw password，原始明文密码
def hash_password(raw: str) -> str:
    return password_hasher.hash(raw)

def verify_password(raw: str, hashed: str) -> bool:
    return password_hasher.verify(raw, hashed)


# 登录成功后返回一个 token, token 中包含用户 id 和过期时间，过期时间使用 ACCESS_TOKEN_EXPIRE_MINUTES 设置
def create_access_token(user_id: int) -> str:
    # 载荷
    payload = {"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# 解码
def decode_token(token: str):
    try:
        # 解码
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录 ")


#  Authorization的格式 : Bearer token
# 鉴权 并且 返回 当前的 user
def get_current_user(
        db: Annotated[Session, Depends(get_db)],

        # Header() 会自动去读请求头 Authorization（参数名对得上，不用写 alias）。
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)]
) -> User:
    # 没带 Authorization 头，或格式不是 Bearer xxx
    if credentials is None:
        raise HTTPException(status_code=401, detail="请先登录")

    # credentials.credentials 就是纯 token，不带 "Bearer "
    user_id = decode_token(credentials.credentials)

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")

    return user

