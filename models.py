from sqlalchemy import String, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from datetime import datetime, timezone

from database import Base


# 定义 Book 表
class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50))
    author: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="想读")
    #  创建时间, 默认当前时间, 时区为 utc, 创建实例时自动生成
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda : datetime.now(timezone.utc))

    # 上面的都是 书 本身的属性， 接下来是第二阶段， 每本 书 都有自己的主人
    # 这里的 索引 是一个加速查询的工具， 但是会增加写入的开销， 可以计入笔记
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # 外键，关联 users 表的 id 列，不能为空，加索引。

    owner: Mapped["User"] = relationship(back_populates="books")

    # 联合索引：(owner_id, created_at)
    #   列表查询是 WHERE owner_id = ? ORDER BY created_at DESC LIMIT 10
    #   单列索引只能加速过滤，排序还要额外开销；联合索引让过滤+排序一次完成
    #   注意末尾的逗号：__table_args__ 必须是元组，少了逗号它就是个普通对象
    __table_args__ = (
        Index("ix_book_owner_created", "owner_id", "created_at"),
    )

# 定义 User 表
class User(Base):
    __tablename__ = "users"

    # 第二阶段， 用户
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    # 密码哈希值, 保护用户隐私
    hashed_password: Mapped[str] = mapped_column(String(100))

    books: Mapped[list[Book]] = relationship(back_populates="owner")



