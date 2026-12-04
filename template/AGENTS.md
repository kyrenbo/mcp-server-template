# AGENTS.md

本文件供 AI 编码助手（Claude Code / Codex / Cursor 等）了解本仓库约定。

## 项目速览

- **这是什么**：一个 MCP (Model Context Protocol) server，基于官方 Python SDK 的 FastMCP。
- **运行**：`python -m {{PKG_NAME}}.server`（stdio 传输）
- **测试**：`pytest tests/ -q`（含 MCP 协议端到端冒烟测试）
- **检查**：`ruff check .`

## 代码约定

1. **分层铁律**：业务逻辑写在 `server.py` 的 `_<tool>_impl` 普通函数，`@mcp.tool()` 薄壳只做转发。impl 层绝不 import mcp —— 这保证工具逻辑可脱离 MCP 环境单测。
2. **依赖锁定**：`mcp>=1.2.0,<2`（2.x 改名 MCPServer 不兼容）。升级前先读官方迁移指南。
3. **docstring 即产品**：工具的 docstring 是模型可见的说明书，必须写清参数格式与返回结构。
4. **提交信息**：中文，`feat:/fix:/docs:` 前缀 + 要点列表。

## 新增工具的步骤

1. 写 `_<name>_impl(payload) -> str`（返回 `json.dumps(..., ensure_ascii=False)`）
2. 加 `@mcp.tool()` 薄壳（签名与 docstring 面向模型）
3. 在 `tests/test_server.py` 加 impl 测试与注册断言
