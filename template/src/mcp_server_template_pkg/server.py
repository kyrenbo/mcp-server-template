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
# 第二个示例：数据获取类工具 + 三级降级示范（不联网，内存模拟外部源）
# ---------------------------------------------------------------------------

class DataUnavailableError(Exception):
    """模拟外部数据源不可得（真实项目中对应 API 超时/限流/断网）"""


# 内存模拟数据源（演示用；真实项目替换为 API 客户端）
_FAKE_QUOTES = {
    'DEMO': {'price': 42.0, 'change_pct': 1.25},
    'EXAMPLE': {'price': 7.8, 'change_pct': -0.4},
}


def _fetch_quote_impl(symbol: str) -> str:
    """数据获取类工具的降级示范：绝不抛异常给模型。

    三级降级：
    1. 内存命中 → 正常返回
    2. 未知名 → 结构化错误 {"error": ..., "hint": ...}，模型可自行纠正重试
    3. 模拟源故障 → {"error": ..., "fallback": ...} 引导模型换路径
    """
    text = symbol.strip().upper()
    if not text:
        return json.dumps(
            {'error': '参数错误: symbol 不能为空',
             'hint': '传入代码，如 DEMO / EXAMPLE'},
            ensure_ascii=False)

    # 模拟"外部源故障"：以 ! 开头的 symbol 触发降级路径，便于演示
    if text.startswith('!'):
        return json.dumps(
            {'error': '数据源暂时不可得（模拟降级示范）',
             'fallback': '改用 WebSearch 检索，或稍后重试'},
            ensure_ascii=False)

    quote = _FAKE_QUOTES.get(text)
    if quote is None:
        known = ', '.join(sorted(_FAKE_QUOTES))
        return json.dumps(
            {'error': f'未知名: {text}', 'hint': f'演示数据仅含 {known}'},
            ensure_ascii=False)

    return json.dumps({'symbol': text, **quote}, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 第三个示例：MCP Resources 原语（静态资源 + 参数化模板资源）
# 资源=可订阅的只读数据；与工具的区别：工具是模型主动调用做动作，
# 资源是客户端可拉取/订阅的数据面。
# ---------------------------------------------------------------------------

SERVER_VERSION = '0.1.0'


def _server_info_impl() -> str:
    """静态资源实现：server 自描述信息（客户端发现能力的机器可读清单）"""
    return json.dumps({
        'name': '{{SERVER_TITLE}}',
        'version': SERVER_VERSION,
        'tools': ['echo', 'health', 'fetch_quote'],
        'resources': ['info://server', 'quote://{symbol}'],
        'prompts': ['analyze_quote'],
    }, ensure_ascii=False)


def _quote_resource_impl(symbol: str) -> str:
    """模板资源实现：按代码取报价（数据面；与 fetch_quote 工具共用数据源）"""
    text = (symbol or '').strip().upper()
    quote = _FAKE_QUOTES.get(text)
    if quote is None:
        return json.dumps(
            {'error': f'未知名: {text}',
             'hint': '资源 URI 形如 quote://DEMO'},
            ensure_ascii=False)
    return json.dumps({'symbol': text, **quote}, ensure_ascii=False)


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


@mcp.tool()
def fetch_quote(symbol: str) -> str:
    """查询模拟行情报价（演示数据获取类工具的降级写法）。

    降级示范：未知名返回结构化错误供模型纠正重试；
    以 ! 开头的代码触发"数据源不可得"路径返回 fallback 建议。
    真实项目中将内存模拟替换为外部 API 客户端，降级结构保持不变。

    Args:
        symbol: 代码（DEMO / EXAMPLE；!开头演示故障路径）

    Returns:
        JSON：报价 {"symbol","price","change_pct"} 或结构化错误
    """
    return _fetch_quote_impl(symbol)


@mcp.resource('info://server',
              name='server 自描述',
              description='server 名称/版本/能力清单（机器可读）',
              mime_type='application/json')
def server_info() -> str:
    """info://server —— 静态资源：server 自描述"""
    return _server_info_impl()


@mcp.resource('quote://{symbol}',
              name='行情报价资源',
              description='按代码取模拟报价（模板资源，URI 形如 quote://DEMO）',
              mime_type='application/json')
def quote_resource(symbol: str) -> str:
    """quote://{symbol} —— 模板资源：参数化数据面"""
    return _quote_resource_impl(symbol)


# ---------------------------------------------------------------------------
# 第四个示例：MCP Prompts 原语（可复用对话模板）
# prompt=预置的提问框架；事实由本 server 的工具/资源提供，模型负责解读。
# ---------------------------------------------------------------------------

def _analyze_quote_prompt_impl(symbol: str) -> str:
    """拼假引导模板：让模型先取数再解读（数据获取与解读职责分离）"""
    return f"""请分析 {symbol.strip().upper()} 的最新报价。

步骤：
1. 调用 fetch_quote 工具获取 {symbol.strip().upper()} 的报价（不要凭记忆编造价格）
2. 解读价格与涨跌幅的含义
3. 若工具返回结构化错误（error 字段），按 hint/fallback 建议处理，不要重复重试"""


@mcp.prompt()
def analyze_quote(symbol: str) -> str:
    """生成行情解读提示：先取数后解读，禁止编造数据。

    Args:
        symbol: 代码（DEMO / EXAMPLE）
    """
    return _analyze_quote_prompt_impl(symbol)


def _print_banner() -> None:
    """启动横幅打 stderr——stdout 是 JSON-RPC 数据通道，日志混入会被客户端判为污染帧"""
    import sys as _sys
    print(f'{{SERVER_TITLE}} MCP server 启动：{{BANNER_TEXT}}', file=_sys.stderr)
    print('传输 stdio | 工具: echo, health, fetch_quote', file=_sys.stderr)


def main() -> None:
    """命令行入口（stdio 传输）"""
    parser = argparse.ArgumentParser(description='{{SERVER_TITLE}} MCP Server')
    parser.add_argument('--version', action='version', version='%(prog)s 0.1.0')
    parser.add_argument('--no-banner', action='store_true',
                        help='不打印启动横幅（脚本/自动化场景）')
    args = parser.parse_args()
    if not args.no_banner:
        _print_banner()
    mcp.run()


if __name__ == '__main__':
    main()
