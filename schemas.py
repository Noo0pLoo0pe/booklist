from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# Book input schema for creating a new book
class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    author: str = Field(min_length=1, max_length=30)
    status: str = "想读"


# Book output schema for returning a book
class BookOut(BaseModel):
    # 这个也可以计入笔记
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    status: str
    created_at: datetime


# Book page schema for returning a page of books
class BookPage(BaseModel):
    total: int
    books: list[BookOut]

# Book update schema for updating a book
class BookUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=50)
    author: str | None = Field(None, min_length=1, max_length=30)
    status: str | None = None

# User schema for returning a user
class UserIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str = Field(min_length=3, max_length=20)

    password: str = Field(min_length=8, max_length=32)

# User output schema for returning a user
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str

# 这个 `TokenOut` 是**登录成功后，返回给前端的 JSON 结构**，`token_type="bearer"` 就是告诉前端：
# 这个 token 要放在请求头里，格式是 `Authorization: Bearer <access_token>`
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
