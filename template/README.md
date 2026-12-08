# {{SERVER_TITLE}}

{{DESCRIPTION}}

由 [mcp-server-template](https://github.com/kyrenbo/mcp-server-template) 生成。

## 快速开始

```bash
pip install -e .[dev]
pytest        # 单元测试 + MCP 协议端到端冒烟
python -m {{PKG_NAME}}.server   # stdio 模式启动
```

## MCP 客户端配置

```json
{ "mcpServers": { "{{SERVER_TITLE}}": { "command": "{{PKG_NAME}}" } } }
```

## Docker 部署

```bash
docker build -t {{PKG_NAME}} .
docker run -i --rm {{PKG_NAME}}   # stdio 传输：-i 保持 stdin，本地客户端可直接 spawn
```

stdio 传输不监听端口；要远程访问可在容器前放一层网桥（如 supergateway）把 stdio 转 SSE/WS：

```bash
docker run -i --rm {{PKG_NAME}} | npx -y supergateway --stdio "cat" --outputTransport sse
```

## 环境要求

Python 3.10+。依赖 `mcp>=1.2.0,<2`（2.x 改名 MCPServer 不兼容，见 AGENTS.md）。
