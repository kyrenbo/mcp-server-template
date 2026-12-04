"""生成器与模板完整性测试——保证模板永远可用（自检 CI 的本地等价物）"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / 'generator' / 'init_mcp_server.py'


@pytest.fixture(scope='module')
def generated(tmp_path_factory):
    """生成一个示例项目（模块级共享，跑一次生成器）"""
    out = tmp_path_factory.mktemp('gen')
    result = subprocess.run(
        [sys.executable, str(GENERATOR), '--name', 'demo-server',
         '--title', 'Demo Server', '--author', 'tester',
         '--description', '演示项目', '--out', str(out)],
        capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    return out / 'demo-server'


class TestGenerator:
    def test_structure_complete(self, generated):
        """生成的项目必须包含全部关键文件"""
        for rel in ('pyproject.toml', 'README.md', 'AGENTS.md', 'CHANGELOG.md',
                    'LICENSE', '.gitignore', '.github/workflows/ci.yml',
                    'src/demo_server/__init__.py', 'src/demo_server/server.py',
                    'tests/conftest.py', 'tests/test_server.py', 'tests/test_smoke.py'):
            assert (generated / rel).exists(), f'缺少 {rel}'

    def test_no_placeholder_left(self, generated):
        """生成文件不得残留本模板占位符（GitHub Actions 的 ${{ }} 是合法语法）"""
        import re
        for f in generated.rglob('*'):
            if f.is_file() and f.suffix in ('.py', '.md', '.toml', '.yml', '.txt'):
                content = f.read_text(encoding='utf-8')
                leftover = re.findall(r"(?<!\$)\{\{[A-Z_]+\}\}", content)
                assert not leftover, f'{f.name} 残留占位符: {leftover}'

    def test_slugs_are_valid_identifiers(self, generated):
        """包名必须是合法标识符（连字符已转下划线）"""
        pkg_dir = generated / 'src' / 'demo_server'
        assert pkg_dir.is_dir()
        compile((pkg_dir / 'server.py').read_text(encoding='utf-8'),
                'server.py', 'exec')

    def test_duplicate_name_rejected(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'dup-server', '--out', str(tmp_path)],
            capture_output=True, text=True, timeout=60)
        assert result.returncode == 0
        # 再生成同名 → 报错退出
        again = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'dup-server', '--out', str(tmp_path)],
            capture_output=True, text=True, timeout=60)
        assert again.returncode != 0 and '已存在' in (again.stderr + again.stdout)


class TestGeneratedProjectRuns:
    """终极自检：在生成的项目里真实跑 pytest（含 MCP 协议冒烟）"""

    def test_generated_project_pytest_passes(self, generated):
        env_python = sys.executable
        result = subprocess.run(
            [env_python, '-m', 'pytest', 'tests/', '-q', '--no-header', '-x'],
            cwd=generated, capture_output=True, text=True, timeout=180,
            env={**__import__('os').environ,
                 'PYTHONPATH': str(generated / 'src'),
                 'PYTHONDONTWRITEBYTECODE': '1'})
        assert result.returncode == 0, (
            f"生成项目的测试失败:\n{result.stdout[-2000:]}\n{result.stderr[-1000:]}")

    def test_generated_json_tools_work(self, generated):
        """生成的 server impl 可独立调用（不启动 MCP 进程）"""
        result = subprocess.run(
            [sys.executable, '-c',
             'import sys; sys.path.insert(0, "src");'
             'from demo_server.server import _echo_impl;'
             'import json; print(json.loads(_echo_impl("hi"))["echo"])'],
            cwd=generated, capture_output=True, text=True, timeout=60)
        assert result.returncode == 0 and result.stdout.strip() == 'hi'
