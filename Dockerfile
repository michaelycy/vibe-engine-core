FROM python:3.10-slim

WORKDIR /app

# 安装底层编译依赖（部分向量数据库和密码学库需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
  build-essential \
  curl \
  && rm -rf /var/lib/apt/lists/*

# 复制依赖并安装
COPY ./requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 声明代码挂载目录
VOLUME /workspace

# 暴露端口：8501(Streamlit UI), 8000(FastAPI/MCP)
EXPOSE 8501 8000

# 复制核心逻辑代码
COPY ./vibe_core.py /app/vibe_core.py
COPY ./runtime_bootstrap.py /app/runtime_bootstrap.py
COPY ./core /app/core
COPY ./vibe_ui.py /app/vibe_ui.py
COPY ./vibe_server.py /app/vibe_server.py
COPY ./entrypoint.sh /app/entrypoint.sh

RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
