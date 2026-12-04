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


class TestFetchQuoteImpl:
    """数据获取类工具的降级行为（三级降级示范）"""

    def test_known_symbol(self):
        result = json.loads(server._fetch_quote_impl('demo'))
        assert result['symbol'] == 'DEMO' and 'price' in result

    def test_unknown_symbol_structured_error(self):
        """未知名返回结构化错误 + hint，不抛异常"""
        result = json.loads(server._fetch_quote_impl('NOPE'))
        assert 'error' in result and 'hint' in result
        assert 'DEMO' in result['hint']

    def test_bang_symbol_triggers_fallback(self):
        result = json.loads(server._fetch_quote_impl('!demo'))
        assert 'error' in result and 'fallback' in result

    def test_empty_symbol(self):
        result = json.loads(server._fetch_quote_impl('  '))
        assert 'error' in result

    def test_never_raises(self):
        """任何输入都不抛异常（数据工具契约）"""
        for bad in (None, 123, ['x']):
            assert isinstance(server._fetch_quote_impl(str(bad)), str)


class TestToolRegistration:
    def test_all_tools_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert {'echo', 'health', 'fetch_quote'} <= names

    def test_tools_have_docstrings(self):
        """docstring 即模型可见的工具说明，缺失会降低调用质量"""
        tools = asyncio.run(server.mcp.list_tools())
        for t in tools:
            assert (t.description or '').strip(), f'工具 {t.name} 缺少 docstring'
