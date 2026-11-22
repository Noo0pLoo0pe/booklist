**在线演示**：http://101.35.227.27:8000/docs

# booklist

个人书单 API：注册登录后，每个人只能看到和操作自己的书。

## 功能

- 用户注册 / 登录（密码 argon2 哈希，JWT 鉴权）
- 书的增删改查，**按用户隔离**：看不到、也改不了别人的书
- 关键词搜索（书名或作者）、状态筛选、分页
- 5 条接口测试，覆盖成功与失败路径

## 快速开始

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows；macOS/Linux 用 source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env          # macOS/Linux: cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # 生成随机密钥，填进 .env 的 SECRET_KEY

python -m uvicorn main:app --reload
```

`.env` 里只放密钥，**不要提交到 git**（`.gitignore` 已排除）。缺 `SECRET_KEY` 时应用会直接启动失败，而不是带着默认密钥跑起来。

打开 <http://127.0.0.1:8000/docs>。首次启动会自动创建 `booklist.db`，不需要手动建库。

### 三分钟验证

1. `POST /users` 注册，body：`{"username": "alice", "password": "12345678"}`
2. `POST /auth/login` 用同一个 body 登录，拿到 `access_token`
3. `/docs` 右上角 **Authorize** 填入 `Bearer <token>`（或直接给请求加 `Authorization` 头）
4. `POST /books` 建一本书 → `GET /books` 能看到，且只能看到自己的

## 接口

| 方法 | 路径 | 说明 | 鉴权 |
|---|---|---|---|
| POST | `/users` | 注册（用户名重复返回 409） | ❌ |
| POST | `/auth/login` | 登录，换取 token（有效期 30 分钟） | ❌ |
| GET | `/auth/me` | 当前登录用户 | ✅ |
| POST | `/books` | 新建书 | ✅ |
| GET | `/books` | 我的书架（搜索 + 筛选 + 分页） | ✅ |
| GET | `/books/{book_id}` | 书详情（只能看自己的，他人的返回 404） | ✅ + 本人 |
| PATCH | `/books/{book_id}` | 局部更新 | ✅ + 本人 |
| DELETE | `/books/{book_id}` | 删除 | ✅ + 本人 |

列表接口统一返回 `{"total": 3, "books": [...]}`；`total` 是过滤后的总条数，不是本页条数。

**隔离规则**：所有涉及书的读写都按 `owner_id` 过滤，别人的书一律当作"不存在"（返回 404 而不是 403，避免通过状态码探测 id）。

## 目录结构

```
booklist/
├── main.py            入口：建表 + app + 挂路由
├── database.py        engine / Base / SessionLocal / get_db
├── models.py          User、Book（一对多）
├── schemas.py         Pydantic 出入参
├── security.py        密码哈希、JWT 签发/校验、get_current_user
├── dependencies.py    get_own_book（取自己的书，404/403 集中处理）
├── routers/
│   ├── books.py       /books 五个接口
│   ├── users.py       /users 注册 + 某人书架
│   └── auth.py        /auth 登录 + me
└── tests/
    ├── conftest.py    内存库 + get_db 覆盖 + client/auth fixture
    └── test_*.py      5 条用例
```

## 数据模型

```
user 1 ────── N book
     id            id
     username      title / author / status
     hashed_password   created_at
                   owner_id  → user.id
```

`book.owner_id` 是两张表之间唯一的关联，也是数据隔离的依据。

## 三个设计决策

**① 为什么用 JWT，而不是服务端 session**

服务端不用存会话，验签即可，天然支持以后多实例部署；代价是 token 签发后无法立刻作废，只能等它过期。token 里只放 `user_id` 和过期时间，不放用户名或权限——那些会变，变了旧 token 就对不上。

**② 为什么把 "取自己的书" 抽成 `get_own_book` 依赖**

`PATCH` 和 `DELETE` 都要做同一组判断：不存在 → 404，不是本人的 → 403。抽成依赖后两个接口各剩 4 行，而且以后新增写接口时**不会漏判**——漏判的代价是别人能改你的数据。

先判 404 再判 403 也有讲究：反过来能通过状态码差异探测出哪些 id 真实存在。

**③ 为什么列表返回 `{total, books}` 而不是数组**

前端要算页数，必须有总数；以后要加 `has_next` 之类的字段，往信封里加就行，不用改接口形状、不用改前端。

## 测试

```bash
python -m pytest -v
```

5 条用例：建书 201、未登录 401、越权 403、查不到 404、PATCH 只改传了的字段。

测试不碰 `booklist.db`：`conftest.py` 里用 `dependency_overrides` 把 `get_db` 换成内存库，并且每条用例前后建表/删表，所以用例之间互不影响、可以单独运行。

## 已知限制

- SQLite，单文件，不适合多实例并发写
- 没有 CORS 配置，浏览器前端尚不能直接跨域调用
- 没有 Alembic，改表结构需要删库重建
- 搜索用 `LIKE '%关键词%'`，数据量大时无法走索引
