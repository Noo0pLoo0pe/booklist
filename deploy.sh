#!/usr/bin/env bash
# =============================================================================
#  deploy.sh —— 在服务器上一条命令启动「应用 + PostgreSQL」
#
#  用法：
#    1. 在项目目录建 deploy.env（照 deploy.env.example 抄，填口令和密钥）
#    2. bash deploy.sh
#
#  重复执行是安全的：已存在的容器 / volume 不会被重建。
#  deploy.env 不进 git，所以 git pull 不会覆盖你的口令。
# =============================================================================
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"

# --------------------------- 读取配置 ----------------------------------------
if [ -f "$HERE/deploy.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$HERE/deploy.env"
  set +a
fi

: "${DB_PASSWORD:?没配 DB_PASSWORD —— 复制 deploy.env.example 成 deploy.env 再填}"
: "${SECRET_KEY:?没配 SECRET_KEY —— 从本地 .env 里复制过来}"

APP_PORT="${APP_PORT:-8000}"

DB_CONTAINER=booklist-db
APP_CONTAINER=booklist
NETWORK=booklist-net
VOLUME=booklist-pgdata
IMAGE=booklist

# --------------------------- 1. 网络 -----------------------------------------
echo "==> 1/5 网络"
if docker network inspect "$NETWORK" >/dev/null 2>&1; then
  echo "    已存在: $NETWORK"
else
  docker network create "$NETWORK"
  echo "    已创建: $NETWORK"
fi

# --------------------------- 2. 镜像 -----------------------------------------
echo "==> 2/5 拉 postgres:18"
docker pull postgres:18

# --------------------------- 3. 数据库 ---------------------------------------
echo "==> 3/5 数据库容器"
# 注意：postgres:18 的镜像要求挂在 /var/lib/postgresql，
# 不是老版本的 /var/lib/postgresql/data（挂错会一直 Restarting）
if docker inspect "$DB_CONTAINER" >/dev/null 2>&1; then
  echo "    已存在，启动它"
  docker start "$DB_CONTAINER" >/dev/null
else
  docker run -d \
    --name "$DB_CONTAINER" \
    --network "$NETWORK" \
    -e POSTGRES_PASSWORD="$DB_PASSWORD" \
    -e POSTGRES_DB=booklist \
    -v "$VOLUME":/var/lib/postgresql \
    --restart unless-stopped \
    postgres:18
  echo "    已创建"
fi

echo "    等数据库就绪..."
READY=0
for _ in $(seq 1 30); do
  if docker exec "$DB_CONTAINER" pg_isready -U postgres >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done
if [ "$READY" -ne 1 ]; then
  echo "    !! 60 秒还没就绪，看日志: docker logs $DB_CONTAINER"
  exit 1
fi
echo "    就绪"

# --------------------------- 4. 构建 -----------------------------------------
echo "==> 4/5 构建应用镜像"
cd "$HERE"
git pull --ff-only || echo "    (git pull 跳过)"
docker build -t "$IMAGE" .

# --------------------------- 5. 应用 -----------------------------------------
echo "==> 5/5 应用容器"
if docker inspect "$APP_CONTAINER" >/dev/null 2>&1; then
  echo "    已存在，删掉重建"
  docker stop "$APP_CONTAINER" >/dev/null 2>&1 || true
  docker rm "$APP_CONTAINER" >/dev/null 2>&1 || true
fi

docker run -d \
  --name "$APP_CONTAINER" \
  --network "$NETWORK" \
  -p "$APP_PORT":8000 \
  -e "DATABASE_URL=postgresql+psycopg://postgres:${DB_PASSWORD}@${DB_CONTAINER}:5432/booklist" \
  -e "SECRET_KEY=${SECRET_KEY}" \
  -e ALGORITHM=HS256 \
  -e ACCESS_TOKEN_EXPIRE_MINUTES=30 \
  --restart unless-stopped \
  "$IMAGE"

sleep 3
echo
echo "=== 状态 ==="
docker ps --filter "name=$DB_CONTAINER" --filter "name=$APP_CONTAINER" \
  --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
echo
echo "=== 应用日志（最近 20 行）==="
docker logs --tail 20 "$APP_CONTAINER" 2>&1 || true
echo
echo "打开: http://<公网IP>:$APP_PORT/docs"
