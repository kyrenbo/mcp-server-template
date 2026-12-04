"""{{SERVER_TITLE}} MCP Server。

分层设计：业务逻辑在 `_<tool>_impl` 普通函数（可脱离 MCP 环境单测），
`@mcp.tool()` 薄壳只做参数转发——这是本模板的核心约定，
详见仓库 docs/best-practices.md。

运行方式（stdio 传输）:

    python -m {{PKG_NAME}}.server

或安装后直接使用命令行入口:

    {{PKG_NAME}}
"""

from __future__ import annotations

import argparse
import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    '{{SERVER_TITLE}}',
    instructions='{{DESCRIPTION}} 替换这段为面向 AI 客户端的能力说明：'
                 '告诉模型本 server 提供什么能力、日期/参数的格式约定。',
)


# ---------------------------------------------------------------------------
# 工具实现层（纯函数，可脱离 MCP 单测——务必保持这一层无 MCP 依赖）
# ---------------------------------------------------------------------------

def _echo_impl(text: str) -> str:
    """示例工具实现：原样返回。替换为你自己的业务逻辑。"""
    return json.dumps({'echo': text}, ensure_ascii=False)


def _health_impl() -> str:
    """示例健康检查实现。"""
    return json.dumps({'status': 'ok'}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# MCP 工具注册（薄壳，仅参数转发 + docstring 即模型可见的工具说明）
# ---------------------------------------------------------------------------

@mcp.tool()
def echo(text: str) -> str:
    """回显输入文本（示例工具，替换为你的第一个真实工具）。

    Args:
        text: 任意文本

    Returns:
        JSON：{"echo": 输入文本}
    """
    return _echo_impl(text)


@mcp.tool()
def health() -> str:
    """健康检查：server 是否正常。

    Returns:
        JSON：{"status": "ok"}
    """
    return _health_impl()


def main() -> None:
    """命令行入口（stdio 传输）"""
    parser = argparse.ArgumentParser(description='{{SERVER_TITLE}} MCP Server')
    parser.add_argument('--version', action='version', version='%(prog)s 0.1.0')
    parser.parse_args()
    mcp.run()


if __name__ == '__main__':
    main()
