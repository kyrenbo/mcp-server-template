"""工具实现层单元测试 + 工具注册校验"""
import json

import asyncio

from {{PKG_NAME}} import server


class TestToolImpls:
    def test_echo_impl(self):
        result = json.loads(server._echo_impl('你好'))
        assert result == {'echo': '你好'}

    def test_health_impl(self):
        assert json.loads(server._health_impl()) == {'status': 'ok'}

    def test_echo_impl_handles_unicode(self):
        assert json.loads(server._echo_impl('🎉🚀'))['echo'] == '🎉🚀'


class TestToolRegistration:
    def test_all_tools_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert {'echo', 'health'} <= names

    def test_tools_have_docstrings(self):
        """docstring 即模型可见的工具说明，缺失会降低调用质量"""
        tools = asyncio.run(server.mcp.list_tools())
        for t in tools:
            assert (t.description or '').strip(), f'工具 {t.name} 缺少 docstring'
