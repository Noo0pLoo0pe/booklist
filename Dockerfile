# 起点：一个自带 Python 3.13 的迷你 Linux
FROM python:3.13-slim

# 容器里的工作目录
WORKDIR /app

# 先复制依赖清单（这样只有依赖变了才重新装，利用缓存）
COPY requirements.txt .

# 装依赖，用清华镜像加速
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 再复制项目代码
COPY . .

# 声明容器监听的端口（只是文档作用，实际映射靠 docker run -p）
EXPOSE 8000

# 启动命令。--host 0.0.0.0 必须写：否则只监听容器内部，外面进不来
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
