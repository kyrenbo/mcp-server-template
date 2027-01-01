# 更新日志

## [Unreleased]

### 新增
- **EXAMPLES 注册表守口**：`--list-examples` 是 agent 认识生成器的第一扇窗——清单里的能力必须真实存在于模板 server（名字唯一/逐个锚定 def/CLI 输出覆盖全表），此前只是注释约定，没有牙齿
- **best-practices 第 10 条**：生成器入口是安全边界（`--name` 校验与清单守口的定位说明）

### 文档
- README English 段同步 v0.5–v0.7 关键能力（--banner / 多作者 --author / --dry-run / --name 加固 / {{YEAR}} 动态年份）；AGENTS 测试数量更新（6 → 40+）


### 修复
- **发版离线包补上 `pyproject.toml` 和 `CHANGELOG.md`**：打包清单从第一版起就漏了这两个文件，拿到离线包的人看不到版本号和更新日志。生成器不读这两个文件，离线包的功能不受影响。

## [0.7.0] - 2026-12-27

主题发布：「先看后建 + 安全收口」——生成前可预览清单，`--name` 的路径逃逸封死。

### 修复
- **`--name` 路径逃逸封死**：`--name` 会被拼进输出路径并成为目录名，此前放任任意字符串——`--name ../evil` 会把整棵项目树写到 out 之外（`--dry-run` 同样中招）。现统一校验：字母/数字开头、仅字母数字连字符下划线点，拒绝路径分隔符/绝对路径/`..`/尾点/Windows 保留设备名（CON、AUX、NUL 等）；CLI（rc=2 + 中文原因）、init_server、preview_files 三处收口，另留「目标必须在 out 直接下一层」双保险。测试 17 项（不合法名参数化 / 逃逸名 out 外零落盘 / CLI 出口契约）
- **`{{YEAR}}` 动态取生成当年**：LICENSE 版权行此前写死 2026——跨年之后每个新项目的版权年都停在 2026。现缺省取生成当年（时钟收口在 `_current_year`，可注入测试），显式传 `year` 仍可覆盖；2 项测试（注入 2099 / 占位符零残留 / 显式覆盖）

### 新增
- **生成器 `--dry-run`**：预览将生成的文件清单不落盘——先看清单再决定，清单与实际生成完全一致（守口测试锁定）

## [0.6.0] - 2026-12-10

主题发布：「多作者」——团队项目生成开箱即用。

### 新增
- **生成器 `--author` 支持多作者**：逗号分隔（`--author alice,bob`）生成 TOML authors 数组（`{{AUTHORS_LIST}}` 新占位符）；Homepage URL 取首作者（`{{AUTHOR}}` 语义收紧为单数位）；单作者完全兼容旧写法；3 项测试
- **release workflow**（上一轮入）：推 v* tag 自动打包 generator+template 离线 bundle 附 GitHub Release

## [0.5.0] - 2026-12-10

主题发布：「启动横幅」——生成的 server 带身份横幅，脚本场景可关。

### 新增
- **生成器 `--banner`**：server 启动横幅副文本（默认回退 `--title`）——模板 server 启动时打 **stderr**（stdout 是 JSON-RPC 数据通道，日志混入会被客户端判污染帧）；`--no-banner` 关闭；`{{BANNER_TEXT}}` 占位符随生成器替换（12 → 15 tests）

## [0.4.0] - 2026-12-09

主题发布：「Docker 交付」——生成的项目第一天就能 `docker build`。

### 新增
- **模板 Docker 交付**：Dockerfile（python:3.12-slim 非 root 运行、依赖清单层缓存友好）+ .dockerignore——`{{PKG_NAME}}` 占位符随生成器替换，生成即可 `docker build`
- 生成项目 README 新增「Docker 部署」章节（build/run + supergateway 网桥转 SSE/WS 示例）
- docs/best-practices.md 新增第 9 条「交付形态在第一天就备好」：容器入口与 pyproject 入口一致性由生成链路测试锁住
- 生成链路测试：Dockerfile 复制/占位符替换/ENTRYPOINT 与 pyproject 入口一致防漂移（10 → 12 tests）

## [0.3.0] - 2026-12-08

主题发布：「三原语齐备」——生成的项目自带 tools/resources/prompts 全部范本。

### 新增
- **模板 MCP 三原语补齐**：resources（`info://server` 静态自描述 + `quote://{symbol}` 参数化模板资源）与 prompts（`analyze_quote`——先取数后解读、禁止编造、结构化错误按 hint 处理）
- **模板测试扩容**：三原语注册断言（list_resources/list_resource_templates/list_prompts）+ impl 级结构化错误契约
- **docs/best-practices.md** 新增「三原语都要给范本」设计原则

### 新增
- **模板 MCP 三原语补齐**：resources（`info://server` 静态自描述 + `quote://{symbol}` 参数化模板资源）与 prompts（`analyze_quote`——先取数后解读、禁止编造、结构化错误按 hint 处理）
- **模板测试扩容**：三原语注册断言（list_resources/list_resource_templates/list_prompts）+ impl 级结构化错误契约

## [0.2.0] - 2026-12-05

累积迭代发布。

### 新增
- **fetch_quote 示例工具**：数据获取类三级降级示范（未知名 hint / 模拟故障 fallback），不联网
- **--list-examples**：生成器列出模板内置示例工具（echo/health/fetch_quote）
- **docs/troubleshooting.md**：四类常见问题排查表（连接失败/工具调用/依赖版本/编码问题）

### 修复
- 生成器跳过 `__pycache__`/`.pyc`：py_compile 校验模板时意外生成的缓存会污染模板（UTF-8 解码崩溃）
- AGENTS.md 补充模板卫生与示例清单同步约定

[0.2.0]: https://github.com/kyrenbo/mcp-server-template/compare/v0.1.0...v0.2.0


## [0.1.0] - 2026-12-04

首个发布版本。

### 后续迭代（Unreleased 分支累积）

- 生成器 `--list-examples`：列出模板内置示例工具（echo/health/fetch_quote）

- fetch_quote 示例工具：数据获取类三级降级示范（未知名 hint / 故障 fallback）
- docs/troubleshooting.md：常见问题排查表
- 生成器防御性跳过 __pycache__/.pyc

### 初始发布
- `template/`：生产级 FastMCP server 骨架（impl/薄壳分层、单元测试、MCP 协议冒烟测试、CI 矩阵、AGENTS.md）
- `generator/init_mcp_server.py`：一条命令实例化模板（包名 slugify、占位符替换、防覆盖）
- 自检测试：真实生成项目并在其中跑完整 pytest（模板永不腐烂）
- `docs/best-practices.md`：七条实战最佳实践（impl 分层/mcp<2 锁定/协议冒烟/docstring/错误结构/双平台/主题发版）
