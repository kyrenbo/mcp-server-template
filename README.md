# 🏗️ mcp-server-template

<div align="center">

[![CI](https://github.com/kyrenbo/mcp-server-template/actions/workflows/ci.yml/badge.svg)](https://github.com/kyrenbo/mcp-server-template/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Protocol](https://img.shields.io/badge/Protocol-MCP-orange)

**一条命令生成生产级 MCP Server 项目骨架**

Scaffold production-ready [Model Context Protocol](https://modelcontextprotocol.io) servers from battle-tested templates.

```bash
python generator/init_mcp_server.py --name my-server --out .
```

[快速开始](#-快速开始) · [模板包含什么](#-模板包含什么) · [最佳实践](#-内置的最佳实践) · [English](#english)

</div>

---

## ✨ 模板包含什么

生成的不只是文件——是一个**立即可运行、立即可测试、立即可集成**的 MCP server：

| 组件 | 说明 |
| --- | --- |
| **FastMCP server** | impl/薄壳分层架构：业务逻辑可脱离 MCP 环境单测（`_<tool>_impl` 普通函数 + `@mcp.tool()` 转发薄壳） |
| **三个示例工具** | `echo` / `health` / `fetch_quote`（数据获取类三级降级示范：hint/fallback 结构化错误），替换成你的真实业务 |
| **MCP 三原语示范** | resources（`info://server` 静态 + `quote://{symbol}` 模板资源）+ prompts（`analyze_quote` 先取数后解读纪律） |
| **单元测试** | impl 层测试 + 三原语注册校验（含 docstring 完整性检查） |
| **协议冒烟测试** | 真实启动 server 进程、走 MCP 协议 `initialize → list_tools → call_tool` 全链路 |
| **GitHub Actions CI** | Ubuntu/Windows × Python 3.10-3.13 矩阵 |
| **AGENTS.md** | AI 编码助手（Claude Code/Codex/Cursor）打开仓库即懂约定 |
| **pyproject** | 依赖锁定策略（`mcp<2` 的血泪教训写在注释里）、ruff、pytest 配置 |

## 🚀 快速开始

```bash
# 克隆本仓库（生成器依赖 template/ 目录）
git clone https://github.com/kyrenbo/mcp-server-template.git
cd mcp-server-template

# 一条命令生成你的 server
python generator/init_mcp_server.py \
    --name my-awesome-server \
    --title "My Awesome Server" \
    --author your-name \
    --description "一句话描述" \
    --banner "内网演示环境专用" \
    --out ../

# 多作者项目：--author 逗号分隔（生成 pyproject authors 数组，Homepage 取首作者）
python generator/init_mcp_server.py --name team-server --author alice,bob --out ../

# 先预览将生成的文件清单（不落盘）
python generator/init_mcp_server.py --name my-awesome-server --dry-run

cd ../my-awesome-server
pip install -e .[dev]
pytest          # 全绿——你现在有一个通过协议测试的 MCP server
docker build -t my-awesome-server .   # 可选：开箱即容器化（非 root、层缓存友好）
```

> `--name` 规则：字母/数字开头，仅含字母、数字、连字符、下划线、点（如 `my-awesome-server`）。
> 名字会拼进输出路径并成为目录名，含路径分隔符、`..`、Windows 保留设备名的取值会被
> 直接拒绝（rc=2），生成内容永远只落在 `--out` 的直接下一层。

接入 AI 客户端（Claude Desktop / Qoder / Cursor 等）：

```json
{ "mcpServers": { "my-awesome-server": { "command": "my-awesome-server" } } }
```

## 🛡️ 内置的最佳实践

全部来自我们维护真实 MCP server 的实战教训（见 [docs/best-practices.md](docs/best-practices.md) · [排查表](docs/troubleshooting.md)）：

- **impl/薄壳分层** —— 装饰器直接包业务逻辑是 MCP 测试的最大痛点，模板从结构上杜绝
- **依赖锁定 `mcp<2`** —— 2.x 将 FastMCP 改名为 MCPServer，API 不兼容；升级是迁移项目不是升级依赖
- **协议冒烟测试进 CI** —— "单测全绿但客户端连不上"是 MCP 开发最常见的坑
- **docstring 即产品** —— 工具说明是模型可见的，模板强制校验其存在
- **三原语都要给范本** —— resources/prompts 与 tools 一起给出最小实现：事实由 server 计算，模型只做规划/解读
- **Docker 交付开箱即用** —— 模板自带 Dockerfile（python:3.12-slim 非 root、层缓存友好）与 .dockerignore，生成即可 `docker build`；stdio 容器化接 supergateway 网桥的写法在生成的 README 里
- **Windows × Linux 矩阵** —— stdio 子进程行为在两个平台差异很大

## 🤖 自检 CI：模板永不腐烂

本仓库的 CI 不只是跑测试——**每次提交都用生成器真实生成一个新项目，在生成的项目里安装依赖并跑完整测试**。模板坏了，CI 立刻知道。

## 🧪 开发与测试（本仓库）

```bash
pip install pytest
pytest tests/ -q   # 6 个测试：生成结构/占位符清零/标识符合法性/重复名拒绝/生成项目可跑/工具可调用
```

## 🔄 版本历史

当前版本 **v0.7.0「先看后建 + 安全收口」**（2026-12-27）——`--dry-run` 先预览将生成的文件清单再决定；`--name` 的路径逃逸封死（拒绝 `..`、绝对路径与 Windows 保留设备名），LICENSE 版权年动态取生成当年。
完整历史详见 [CHANGELOG.md](CHANGELOG.md)。

## 📄 许可证

[MIT](LICENSE)。生成项目使用的模板内容同样遵循 MIT——请保留模板中的版权声明或在你的项目中替换为自己的。

---

<a id="english"></a>
## English

**mcp-server-template** scaffolds production-ready MCP servers in one command:

```bash
python generator/init_mcp_server.py --name my-server --out .
```

The generated project ships with an impl/shell layered FastMCP server, unit tests, an **end-to-end protocol smoke test** (real process, stdio transport, initialize → list_tools → call_tool), GitHub Actions matrix CI, and an AGENTS.md for AI coding assistants.

Every CI run on this repo **bootstraps a real project via the generator and runs its tests** — the template can never rot silently. Use `--list-examples` to preview built-in example tools (echo / health / fetch_quote), and `--dry-run` to preview the file list before anything is written.

Recent additions: `--banner` (server identity banner on stderr, `--no-banner` to silence), multi-author `--author alice,bob` (TOML authors array), and **`--name` hardening** — path traversal, absolute paths and Windows reserved device names are rejected with a rc=2 message, so generation can never write outside `--out`. `{{YEAR}}` in the LICENSE is resolved to the generation year instead of being hardcoded.

Best practices baked in come from maintaining real MCP servers: pinned `mcp<2` (2.x renamed FastMCP), impl/shell separation for testability, protocol smoke in CI, and docstring-as-product validation. See [docs/best-practices.md](docs/best-practices.md) · [排查表](docs/troubleshooting.md).

MIT licensed.
