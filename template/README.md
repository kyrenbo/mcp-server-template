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

## 环境要求

Python 3.10+。依赖 `mcp>=1.2.0,<2`（2.x 改名 MCPServer 不兼容，见 AGENTS.md）。
