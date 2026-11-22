from typing import Annotated

from fastapi import APIRouter, Depends, Path, HTTPException, Query
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_own_book
from models import User, Book
from schemas import BookOut, BookIn, BookPage, BookUpdate
from security import get_current_user

# 1. 创建路由实例
router = APIRouter(
    prefix="/books",           # 这个文件下所有接口统一前缀 /users
    tags=["books"]               # 文档 /docs 里分组标签
)

# ============================================================
# 书：五个接口
# ============================================================
@router.post("", response_model=BookOut, status_code=201)
def create_book(
    payload: BookIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    book = Book(
        title=payload.title,
        author=payload.author,
        status=payload.status,
        owner_id=user.id,  # 主人从 token 来，不从请求体来
    )
    db.add(book)
    db.commit()
    return book


@router.get("", response_model=BookPage)
def read_book_list(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    # 关键词：匹配书名或作者，1~20 字，不传就不过滤
    q: Annotated[str | None, Query(max_length=20)] = None,
    # 状态：想读 / 在读 / 读完，精确匹配
    status: Annotated[str | None, Query()] = None,
    # 跳过前几条：第 n 页就是 skip = (n - 1) * limit
    skip: Annotated[int, Query(ge=0)] = 0,
    # 每页条数：1~50，上限防止有人一次拉走全表
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    # 数据隔离就这一句：只查自己的书
    stmt = select(Book).where(Book.owner_id == user.id)

    if q:
        keyword = f"%{q}%"  # 两边加 % 表示"包含"
        stmt = stmt.where(or_(Book.title.ilike(keyword), Book.author.ilike(keyword)))

    if status:
        stmt = stmt.where(Book.status == status)

    # 总数：数的是"过滤后的 stmt"，条件自动一致；不是本页条数
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))

    # 当前页：同一时间创建的书可能排序相同，用 id 兜底，翻页才稳定
    rows = db.scalars(
        stmt.order_by(Book.created_at.desc(), Book.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    return {"total": total, "books": rows}


# 详情：登录用户根据 id 获取自己的书
@router.get("/{book_id}", response_model=BookOut)
def get_book(
    db: Annotated[Session, Depends(get_db)],
    book_id: Annotated[int, Path(ge=1)],
    user: Annotated[User, Depends(get_current_user)]
):
    book = db.get(Book, book_id)
    # 不存在 和 不是自己的，都返回 404：不让别人从状态码差异探测出 id 是否存在
    if book is None or book.owner_id != user.id:
        raise HTTPException(status_code=404, detail=f"图书 id={book_id} 不存在")
    return book


@router.patch("/{book_id}", response_model=BookOut)
def update_book(
    book: Annotated[Book, Depends(get_own_book)],
    payload: BookUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    # exclude_unset：只取客户端真正传了的字段，没传的保持原样
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="至少要改一个字段")

    # setattr 按字段名批量赋值，以后加字段不用改这里
    for key, value in data.items():
        setattr(book, key, value)

    db.commit()
    return book


@router.delete("/{book_id}", status_code=204)
def delete_book(
    book: Annotated[Book, Depends(get_own_book)],
    db: Annotated[Session, Depends(get_db)],
):
    db.delete(book)
    db.commit()
    return None
