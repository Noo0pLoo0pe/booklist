# booklist

个人书单 API：注册登录后，每个人只能看到和操作自己的书。

- **前端页面**：http://101.35.227.27:8000/
- **接口文档**：http://101.35.227.27:8000/docs

## 功能

- 用户注册 / 登录（密码 argon2 哈希，JWT 鉴权）
- 书的增删改查，**按用户隔离**：看不到、也改不了别人的书
- 关键词搜索（书名或作者）、状态筛选、分页
- 自带一个单页前端（登录、列表、添加、改状态、删除）
- 6 条接口测试，覆盖成功与失败路径

## 技术栈

| 层 | 用什么 |
|---|---|
| Web | FastAPI + Uvicorn |
| ORM | SQLAlchemy 2.0（`Mapped[]` 写法） |
| 数据库 | **PostgreSQL 18**（驱动 psycopg 3） |
| 鉴权 | PyJWT + pwdlib(argon2) |
| 测试 | pytest（跑在独立的测试库上） |
| 部署 | Docker + Docker Compose 风格的两个容器 |

## 快速开始（本地）

### 1. 准备 PostgreSQL

本地需要有一个跑着的 PostgreSQL，并建两个库：

```bash
psql -U postgres -c "create database booklist"          # 开发库
psql -U postgres -c "create database booklist_test"     # 测试库
```

### 2. 配环境变量

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env            # macOS/Linux: cp .env.example .env
```

`.env` 里要填四项：

```bash
SECRET_KEY=用下面这条命令生成
# python -c "import secrets; print(secrets.token_hex(32))"
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=postgresql+psycopg://postgres:口令@127.0.0.1:5432/booklist
```

测试还需要一个（见「测试」一节）：

```bash
TEST_DATABASE_URL=postgresql+psycopg://postgres:口令@127.0.0.1:5432/booklist_test
```

> `.env` **不要提交到 git**（`.gitignore` 已排除）。缺 `DATABASE_URL` 时应用会直接启动失败，
> 而不是悄悄连到别的库。

### 3. 跑起来

```bash
python -m uvicorn main:app --reload
```

- 前端：<http://127.0.0.1:8000/>
- 文档：<http://127.0.0.1:8000/docs>

首次启动会自动建表（`Base.metadata.create_all`），不需要手动执行 DDL。

### 三分钟验证

1. 打开首页 → 注册一个账号（用户名 3–20 字，密码 8–32 字）
2. 登录后加一本书 → 列表里能看到
3. 换个账号登录 → 看不到别人那本
4. 打开 `<BASE>/docs`，右上角 Authorize 填 `Bearer <token>` 也能调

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

**隔离规则**：所有涉及书的读写都按 `owner_id` 过滤，别人的书一律当作"不存在"
（返回 404 而不是 403，避免通过状态码探测 id）。

## 目录结构

```
booklist/
├── main.py             入口：建表 + app + 挂路由 + 挂前端
├── database.py         engine / Base / SessionLocal / get_db（连哪个库由 .env 决定）
├── models.py           User、Book（一对多）
├── schemas.py          Pydantic 出入参
├── security.py         密码哈希、JWT 签发/校验、get_current_user
├── dependencies.py     get_own_book（取自己的书，404/403 集中处理）
├── static/index.html   单页前端（纯 HTML+CSS+JS，零依赖）
├── routers/
│   ├── books.py        /books 五个接口
│   ├── users.py        /users 注册
│   └── auth.py         /auth 登录 + me
├── tests/
│   ├── conftest.py     测试库 + get_db 覆盖 + client/auth fixture
│   ├── test_pg_connected.py   断言测试真的跑在 PostgreSQL 上
│   └── test_*.py       5 条接口用例
├── Dockerfile          应用镜像
├── deploy.sh           服务器上一键部署（应用 + 数据库两个容器）
└── deploy.env.example  部署参数模板（真实值放 deploy.env，不进 git）
```

## 数据模型

```
users 1 ────── N book
      id            id
      username      title / author / status
      hashed_password   created_at (timestamptz)
                    owner_id  → users.id
```

`book.owner_id` 是两张表之间唯一的关联，也是数据隔离的依据。

> 表名从 `user` 改成了 `users`：`user` 是 SQL 保留字，不加双引号会被当成"当前登录角色"这个内置函数。

## 索引优化

列表接口的查询是：

```sql
SELECT * FROM book WHERE owner_id = ? ORDER BY created_at DESC LIMIT 10;
```

在 2000 行数据下实测：

| 索引 | 执行计划 | 扫描行数 | 耗时 |
|---|---|---|---|
| 只有单列 `ix_book_owner_id` | `Bitmap Heap Scan` + `Sort (top-N heapsort)` | 2000 | 0.62 ms |
| 联合索引 `(owner_id, created_at)` | `Index Scan` | 10 | 0.06 ms |

**快的不是"有索引"，而是"索引能同时满足过滤和排序"。**

单列索引只能定位 `owner_id = 3` 的那 2000 行，排序还得在内存里做一次；
联合索引 `(owner_id, created_at)` 在 B+ 树里就是"先按 owner_id 分组、组内按 created_at 有序"，
所以过滤 + 排序 + `LIMIT 10` 一次完成，只读 10 行。

索引定义在 `models.py` 的 `__table_args__` 里，建表时自动创建。

## 三个设计决策

**① 为什么用 JWT，而不是服务端 session**

服务端不用存会话，验签即可，天然支持以后多实例部署；代价是 token 签发后无法立刻作废，
只能等它过期。token 里只放 `user_id` 和过期时间，不放用户名或权限——那些会变，变了旧 token 就对不上。

**② 为什么把"取自己的书"抽成 `get_own_book` 依赖**

`PATCH` 和 `DELETE` 都要做同一组判断：不存在 → 404，不是本人的 → 403。抽成依赖后两个接口各剩几行，
而且以后新增写接口时**不会漏判**——漏判的代价是别人能改你的数据。

先判 404 再判 403 也有讲究：反过来能通过状态码差异探测出哪些 id 真实存在。

**③ 为什么列表返回 `{total, books}` 而不是数组**

前端要算页数，必须有总数；以后要加 `has_next` 之类的字段，往信封里加就行，
不用改接口形状、不用改前端。

## 测试

```bash
python -m pytest -v
```

6 条用例：建书 201、未登录 401、越权 403、查不到 404、PATCH 只改传了的字段、
**以及一条"确认测试真的跑在 PostgreSQL 上"**。

**测试用独立的库 `booklist_test`**，不碰开发库：

- `conftest.py` 用 `dependency_overrides` 把 `get_db` 换成测试库
- 每条用例前后 `create_all` / `drop_all`，用例之间互不影响
- 库地址来自 `TEST_DATABASE_URL`，**不是** `DATABASE_URL`——写错会把你开发库的表删掉

> 为什么要那条"连的是不是 PG"的断言：早先 `conftest.py` 用 SQLite 内存库，
> 测试全绿，但**根本没测 PostgreSQL**。SQLite 不拦的（超长字符串、保留字、时区格式），
> 线上才炸。这条断言就是防止重蹈覆辙。

## 部署

本地 `git push` → 服务器 `git pull` → `bash deploy.sh`。

`deploy.sh` 做四件事：拉 postgres 镜像、起数据库容器（带 volume）、构建应用镜像、重建应用容器（带 `--restart unless-stopped`）。重复执行是安全的。

## 已知限制

- 没有 Alembic：改表结构要靠删库重建，正式项目该补上
- 搜索用 `ILIKE '%关键词%'`：前置通配符走不了索引，数据量上万会慢
- 单实例部署：没有多副本、没有负载均衡
- 没有 CORS 配置：前后端同源部署所以不需要，分离部署要加
- 没有 HTTPS：现在是 `http://IP:8000`，正式上线该挂域名 + Nginx
