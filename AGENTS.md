# AGENTS.md

本文件供 AI 编码助手（Claude Code / Codex / Cursor / Qoder 等）了解本仓库约定。

## 项目速览

- **这是什么**：MCP server 项目模板 + 生成器。`template/` 是带占位符的项目骨架，`generator/init_mcp_server.py` 把它实例化为新项目。
- **测试**：`pytest tests/ -q`（40+ 用例：生成结构/占位符清零/示例清单守口/真实生成并跑其测试的终极自检）
- **检查**：`ruff check .`

## 关键设计

1. **占位符体系**：模板文件用 `{{PKG_NAME}}` / `{{SERVER_TITLE}}` / `{{AUTHOR}}` / `{{YEAR}}` / `{{DESCRIPTION}}`；物理包目录名固定为 `mcp_server_template_pkg`（生成时整目录改名为用户包名）。GitHub Actions 的 `${{ }}` 是合法语法不是占位符，测试断言会排除 `$` 前缀。
2. **自检测试的代价**：`tests/test_generator.py::TestGeneratedProjectRuns` 会 subprocess 真实生成项目并跑 pytest（含 MCP 协议冒烟），耗时约 5 秒——这是本仓库的价值所在，不要为了提速删掉它。
3. **generator 依赖 template/**：两者必须同仓库同 commit，生成器单独发布不可行。
4. **模板目录禁止跑 py_compile**：会在 template/ 生成 __pycache__ 污染模板（生成器已防御性跳过，但别制造垃圾）。验证模板语法用自检测试（真实生成后编译）。
5. **排查文档**：用户侧问题先查 docs/troubleshooting.md；本仓库自身踩的新坑也要回填到排查表。
6. **示例工具清单**：generator/init_mcp_server.py 的 EXAMPLES 常量与模板实际工具必须同步维护（新增示例工具时两处都改）。

## 约定

- 提交信息：中文，`feat:/fix:/docs:` 前缀
- Python 3.10+；测试环境需要本地已安装 `mcp>=1.2,<2`（生成项目的协议冒烟依赖）
- 修改 template/ 下任何文件后，必须确认自检测试仍全绿
