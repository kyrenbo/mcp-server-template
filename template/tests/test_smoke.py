"""MCP 协议端到端冒烟测试：真实启动 server 并通过协议调用工具"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_protocol_smoke():
    src = str((Path(__file__).resolve().parent.parent / 'src').resolve())
    env = {**os.environ, 'PYTHONPATH': src + os.pathsep + env_pythonpath()}
    params = StdioServerParameters(
        command=sys.executable,
        args=['-m', '{{PKG_NAME}}.server'],
        env=env,
    )

    async def run():
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert {'echo', 'health', 'fetch_quote'} <= {t.name for t in tools.tools}
                r = await session.call_tool('echo', {'text': 'ping'})
                assert json.loads(r.content[0].text) == {'echo': 'ping'}
                r = await session.call_tool('fetch_quote', {'symbol': 'DEMO'})
                assert json.loads(r.content[0].text)['symbol'] == 'DEMO'

    asyncio.run(run())


def env_pythonpath():
    return os.environ.get('PYTHONPATH', '')
