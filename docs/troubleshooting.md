# 常见问题排查表

生成项目后遇到问题时，按此表对症下药。多数条目来自真实踩坑记录。

## 客户端连不上 / "Connection closed"

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| initialize 超时后报 Connection closed | server 启动即崩溃（导入错误/参数错误） | 手动跑 `python -m <pkg>.server` 看真实报错 |
| 偶发 Connection closed，重试可恢复 | stdio 管道 EOF 未级联 | 模板已内置 EOF 级联；自定义管道时记得客户端关 stdin 要连带关 server stdin |
| Windows 独有挂起 | Proactor loop 不支持 `connect_read_pipe` | stdin 用线程泵（模板已内置该方案） |

## 工具调用失败

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `Method not found: tools/call` | server 未实现该路由 | 检查 `@mcp.tool()` 装饰器是否遗漏 |
| 模型不知道有哪些参数 | 工具 docstring 缺失或没写 Args | 补 docstring——它就是模型可见的说明书，模板测试会校验 |
| 参数全传错了类型 | inputSchema 与 impl 签名不一致 | 薄壳签名即 schema 来源，保持两者一致 |

## 依赖与版本

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `ImportError: FastMCP`（或提示 MCPServer） | 装到了 mcp 2.x（改名不兼容） | 锁定 `mcp>=1.2,<2`（模板默认已锁） |
| CI 里 `No module named 'data'` 一类的导入失败 | 测试依赖 cwd 隐式命名空间包 | 测试统一用 `sys.path` 注入 + 直接 import（见 AGENTS.md） |
| CI 与本地 lint 结果不一致 | ruff 版本漂移，新规则只在 CI 生效 | 本地升级 ruff 与 CI 同版本后再 `--fix` |

## 编码问题（Windows 高发）

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| print 中文/emoji 崩溃 `UnicodeEncodeError` | 控制台默认 GBK | 程序入口 `sys.stdout.reconfigure(encoding='utf-8', errors='replace')` |
| subprocess 输出解码失败 `UnicodeDecodeError` | 子进程输出 UTF-8 而父进程按 GBK 解码 | `subprocess.run(..., encoding='utf-8', errors='replace')` + `PYTHONIOENCODING=utf-8` |

## 安装与打包

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `pip install -e .` 报 "Multiple top-level packages discovered" | 仓库顶层多目录（src/docs/tests）触发 setuptools flat-layout 保护 | pyproject 显式声明 `[tool.setuptools] packages = []`（Skill/模板类项目）或改 src-layout |
| 生成的项目 `pip install` 失败 | 占位符残留使 pyproject 非法 TOML | 用 `--list-examples` 与自检测试定位；不要手改模板占位符 |

## 模板自检相关（本仓库特有）

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 生成失败 `FileExistsError` | 目标目录非空 | 换 --out 路径或清空目录 |
| 自检测试报 UTF-8 解码崩溃 | 模板目录混入了 `__pycache__` | 生成器已防御性跳过；清理 `template/**/__pycache__` 后重试 |
| 生成的项目 pytest 挂 | 模板本身坏了 | 这正是自检 CI 的职责——看 CI 里 bootstrap job 日志 |

## 生成器拒绝执行（rc=2，"项目名不合法"）

`--name` 会被拼进输出路径并成为目录名——校验拒绝下列取值是**防路径逃逸的安全设计**，不是故障：

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `--name ../evil` / 含 `/` `\` 被拒 | 路径分隔符会把项目树写到 --out 之外 | 名字只用字母/数字/连字符/下划线/点，另选 `--out` 控制位置 |
| `--name CON` / `aux.txt` 被拒 | Windows 保留设备名，目录会被系统劫持 | 换一个非保留名 |
| `--name "name."` 被拒 | 尾点在 Windows 目录名里非法 | 去掉尾点 |
| 想生成到别的盘符/深层路径 | 名字不承担定位职责 | 用 `--out D:/path/to/dir` 指定输出位置 |

## LICENSE 版权年

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 新生成的项目版权年不是今年 | 旧版本把 `{{YEAR}}` 写死 2026 | 升级到本版本（缺省取生成当年）；需要特定年份时直接改 LICENSE 一行，或以库方式调 `init_server(year='…')` |
| LICENSE 里残留 `{{YEAR}}` 字样 | 模板被手改过、占位符拼写破坏 | 恢复 `{{YEAR}}` 原样重跑生成器；自检测试会咬住占位符残留 |
