# 更新日志

## [0.1.0] - 2026-12-04

首个发布版本。

### 新增
- `template/`：生产级 FastMCP server 骨架（impl/薄壳分层、单元测试、MCP 协议冒烟测试、CI 矩阵、AGENTS.md）
- `generator/init_mcp_server.py`：一条命令实例化模板（包名 slugify、占位符替换、防覆盖）
- 自检测试：真实生成项目并在其中跑完整 pytest（模板永不腐烂）
- `docs/best-practices.md`：七条实战最佳实践（impl 分层/mcp<2 锁定/协议冒烟/docstring/错误结构/双平台/主题发版）
