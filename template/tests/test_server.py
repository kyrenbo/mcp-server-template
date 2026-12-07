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


class TestResourceImpls:
    def test_server_info_lists_capabilities(self):
        info = json.loads(server._server_info_impl())
        assert info['version'] == server.SERVER_VERSION
        assert set(info['tools']) == {'echo', 'health', 'fetch_quote'}
        assert 'info://server' in info['resources']

    def test_quote_resource_known_symbol(self):
        result = json.loads(server._quote_resource_impl('demo'))
        assert result['symbol'] == 'DEMO' and 'price' in result

    def test_quote_resource_unknown_structured_error(self):
        result = json.loads(server._quote_resource_impl('ghost'))
        assert 'error' in result and 'hint' in result   # 资源同样不抛异常


class TestPrimitiveRegistration:
    def test_resources_registered(self):
        resources = asyncio.run(server.mcp.list_resources())
        assert 'info://server' in [str(r.uri) for r in resources]

    def test_resource_templates_registered(self):
        templates = asyncio.run(server.mcp.list_resource_templates())
        assert 'quote://{symbol}' in [t.uriTemplate for t in templates]

    def test_prompts_registered(self):
        prompts = asyncio.run(server.mcp.list_prompts())
        assert 'analyze_quote' in [p.name for p in prompts]

    def test_prompt_instructs_no_fabrication(self):
        """prompt 必须传达「先取数、禁止编造」的纪律"""
        text = server._analyze_quote_prompt_impl('demo')
        assert 'fetch_quote' in text and ('编造' in text or '不要凭记忆' in text)
