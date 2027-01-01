"""EXAMPLES 清单与模板实际能力的一致性守口。

--list-examples 是 agent 认识这个生成器的第一扇窗：清单里列了的能力必须真实
存在于生成的 server 里，否则 agent 按清单评估模板会被误导。此前的约定只写在
EXAMPLES 上方的注释里（「新增示例工具时同步维护」）——约定没有牙齿。
"""
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / 'generator' / 'init_mcp_server.py'
SUBPROCESS_ENV = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
SUBPROCESS_KW = {
    'capture_output': True, 'text': True,
    'encoding': 'utf-8', 'errors': 'replace', 'env': SUBPROCESS_ENV,
}


def _examples_registry():
    """读生成器源码里的 EXAMPLES 注册表：[(工具名, 描述), …]"""
    src = GENERATOR.read_text(encoding='utf-8')
    block = re.search(r'EXAMPLES\s*=\s*\[(.*?)\n\]', src, re.S)
    assert block, 'EXAMPLES 注册表不在预期位置'
    return re.findall(r"\(\s*'([a-z_]+)'\s*,", block.group(1))


def _template_tool_defs():
    """模板 server 里实际定义的工具名（@mcp.tool() 紧跟的 def 名）"""
    server_src = (REPO / 'template' / 'src' / 'mcp_server_template_pkg'
                  / 'server.py').read_text(encoding='utf-8')
    return re.findall(r'@mcp\.tool\(\)\s*\ndef\s+([a-z_]+)', server_src)


class TestExamplesRegistry:
    def test_names_are_unique(self):
        names = _examples_registry()
        assert names, 'EXAMPLES 注册表为空'
        dup = {n for n in names if names.count(n) > 1}
        assert not dup, f'EXAMPLES 有重复条目: {dup}'

    def test_names_exist_in_template_server(self):
        """清单里的每个示例必须真实存在于模板 server（防列了不存在的能力）"""
        server_src = (REPO / 'template' / 'src' / 'mcp_server_template_pkg'
                      / 'server.py').read_text(encoding='utf-8')
        for name in _examples_registry():
            assert re.search(rf'def {name}\(', server_src), \
                f'EXAMPLES 列出的 {name} 在模板 server 里不存在（清单漂移）'

    def test_list_examples_output_covers_the_registry(self):
        """--list-examples 的输出必须覆盖全部注册条目（CLI 层不丢行）"""
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--list-examples'],
            timeout=60, **SUBPROCESS_KW)
        assert result.returncode == 0, result.stderr
        for name in _examples_registry():
            assert name in result.stdout, f'--list-examples 输出缺示例: {name}'
