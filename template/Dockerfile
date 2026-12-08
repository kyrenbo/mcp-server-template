# {{SERVER_TITLE}} MCP stdio server 容器镜像。
# stdio 传输本身不监听端口——容器化后通常经 supergateway 等网桥转 SSE/WS
# 供远程客户端访问（docker run -i 保持 stdin 开启即可被本地客户端 spawn）。
FROM python:3.12-slim

WORKDIR /app

# 先拷依赖清单利用层缓存，再拷源码
COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir .

# 非 root 运行
RUN useradd -m mcpuser
USER mcpuser

ENTRYPOINT ["python", "-m", "{{PKG_NAME}}.server"]
