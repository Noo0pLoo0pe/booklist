from typing import Annotated

from fastapi import Depends, HTTPException, Path
from sqlalchemy.orm import Session

from models import Book, User
from security import get_current_user
from database import get_db




# ============================================================
# 依赖：取"我自己的书"
#   把 404 / 403 的判断集中到一处，PATCH 和 DELETE 共用
# ============================================================
def get_own_book(
    book_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail=f"图书 id={book_id} 不存在")
    if book.owner_id != user.id:
        raise HTTPException(status_code=403, detail="只能操作自己的书")
    return book