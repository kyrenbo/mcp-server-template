# MCP Server 最佳实践

来自维护真实 MCP server 的实战教训。每一条都对应过一次真实的坑。

## 1. impl/薄壳分层（最重要的架构决策）

**反模式**：直接把业务逻辑写进 `@mcp.tool()` 装饰的函数。

问题：装饰后的函数被 SDK 包装，**新旧版本 SDK 行为不同**——有的版本直接返回原函数，有的返回带 `.fn` 属性的包装对象。你的测试会写出一套版本敏感代码。

**正确做法**：

```python
# 逻辑层：纯 Python，绝不 import mcp，任何版本任何环境都能测
def _get_weather_impl(city: str) -> str:
    ...

# 注册层：薄壳，只做转发
@mcp.tool()
def get_weather(city: str) -> str:
    """查询城市天气。..."""
    return _get_weather_impl(city)
```

## 2. 依赖锁定 `mcp<2`

mcp Python SDK 2.x 将 `FastMCP` 改名为 `MCPServer`（`mcp.server.mcpserver`），API 不兼容。官方迁移指南自己都建议：**v1 代码请 pin `mcp<2`**。

把升级 2.x 当作一个迁移项目对待（读迁移指南、改导入、跑全量协议测试），而不是顺手升级依赖版本。

## 3. 协议冒烟测试必须进 CI

"单元测试全绿，但 MCP 客户端连不上"是最常见的翻车方式。原因包括：入口脚本没进 PATH、stdio 环境变量丢失、模块导入路径错。这些只有**真实启动进程 + 走协议**才能暴露：

```python
async def run():
    params = StdioServerParameters(command="your-server")
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            r = await session.call_tool("echo", {"text": "ping"})
```

注意 Windows 下 `StdioServerParameters` 传 `env` 会**整体替换**环境变量——记得带全 `os.environ` 再改。

## 4. docstring 即产品

工具的 docstring 是模型唯一能读到的说明书。写清楚：参数格式约定、返回 JSON 结构、边界情况行为。模板的注册校验测试会强制检查 docstring 非空。

## 5. 错误返回给模型，不要抛异常

MCP 工具抛异常 → 客户端收到工具级错误，模型看到的是模糊失败。更好的做法是返回结构化错误让模型自己决策：

```json
{"error": "日期格式无法解析", "supported": ["2026-01-01", "今天", "明天"]}
```

## 6. Windows × Linux 矩阵

stdio 传输依赖子进程行为，两个平台差异显著（路径分隔符、信号处理、环境变量大小写）。如果你的用户两个平台都有，CI 就两个平台都要测。

## 7. 版本发布用主题制

小步 PR 合并 + 攒够一个主题后统一发版（CHANGELOG + tag + GitHub Release）。发版说明写"用户视角的收益"，不要写 commit 列表。

## 8. 三原语都要给范本（tools/resources/prompts）

只有 tools 的模板教不会用户用另外两类原语。模板内每个原语都给了
最小范本：

- **resources**：`info://server`（静态自描述）+ `quote://{symbol}`
  （参数化模板资源）——数据面与动作面（tools）分离
- **prompts**：`analyze_quote`——事实由 server 的工具/资源提供，
  prompt 只负责"先取数后解读"的任务框架；把降级纪律（结构化错误
  按 hint 处理）带进对话模板层

原则：**事实由 server 计算，模型只做规划/解读，不推断任何数据。**

## 9. 交付形态在第一天就备好（Docker）

"能跑"和"能交付"之间隔着一个 Dockerfile。模板自带：

- **python:3.12-slim 非 root 运行**——`useradd` 后降权，镜像层最小化
- **依赖清单层缓存**——先 `COPY pyproject.toml` 再 `COPY src`，改源码不重装依赖
- **stdio 容器化的现实**——stdio 不监听端口，远程访问要过 supergateway
  一类网桥转 SSE/WS；README 给出接法，避免用户拿 `-p 8080:8080` 白折腾

原则：**容器入口与 pyproject 入口必须指向同一模块**——生成链路测试
锁住这条一致性，改一处不改另一处的漂移会在 CI 被咬住。


## 10. 生成器入口是安全边界

**`--name` 会被拼进输出路径并成为目录名**——生成器入口校验（`validate_project_name`）把路径逃逸、Windows 保留设备名与尾点全部拒绝（rc=2 + 中文原因），并留有「目标必须在 `--out` 直接下一层」的双保险。给生成器加新参数时，凡是会落到文件系统路径上的取值都必须过同一收口，不要相信调用方自己传进来的字符串。清单类输出（`EXAMPLES` / `--list-examples`）与能力注册表的一致性由 `tests/test_examples_guard.py` 钉住：列了不存在的能力就是误导。
