"""生成器与模板完整性测试——保证模板永远可用（自检 CI 的本地等价物）"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / 'generator' / 'init_mcp_server.py'
# 子进程输出统一 UTF-8（生成器含中文输出，Windows 默认 cp936 会解码失败）
SUBPROCESS_ENV = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
SUBPROCESS_KW = {
    'capture_output': True, 'text': True,
    'encoding': 'utf-8', 'errors': 'replace', 'env': SUBPROCESS_ENV,
}


@pytest.fixture(scope='module')
def generated(tmp_path_factory):
    """生成一个示例项目（模块级共享，跑一次生成器）"""
    out = tmp_path_factory.mktemp('gen')
    result = subprocess.run(
        [sys.executable, str(GENERATOR), '--name', 'demo-server',
         '--title', 'Demo Server', '--author', 'tester',
         '--description', '演示项目', '--out', str(out)],
        timeout=60, **SUBPROCESS_KW)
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

    def test_dockerfile_generated_with_pkg_name(self, generated):
        """Docker 交付：Dockerfile/.dockerignore 必须随项目生成且占位符已替换"""
        import re
        dockerfile = (generated / 'Dockerfile').read_text(encoding='utf-8')
        assert 'FROM python:3.12-slim' in dockerfile
        assert '{{PKG_NAME}}' not in dockerfile, 'Dockerfile 残留占位符'
        assert (generated / '.dockerignore').exists()
        match = re.search(r'ENTRYPOINT \["python", "-m", "([^"]+)"\]', dockerfile)
        assert match, 'ENTRYPOINT 格式不符'
        assert match.group(1) == 'demo_server.server'

    def test_entrypoint_matches_pyproject_scripts(self, generated):
        """ENTRYPOINT 模块路径必须与 pyproject 入口一致（防两处漂移）"""
        dockerfile = (generated / 'Dockerfile').read_text(encoding='utf-8')
        pyproject = (generated / 'pyproject.toml').read_text(encoding='utf-8')
        entry_line = next(line for line in dockerfile.splitlines()
                          if line.startswith('ENTRYPOINT'))
        module = entry_line.split('"')[5]   # ENTRYPOINT ["python", "-m", "<module>"]
        assert module in pyproject, f'pyproject 未引用入口模块 {module}'

    def test_slugs_are_valid_identifiers(self, generated):
        """包名必须是合法标识符（连字符已转下划线）"""
        pkg_dir = generated / 'src' / 'demo_server'
        assert pkg_dir.is_dir()
        compile((pkg_dir / 'server.py').read_text(encoding='utf-8'),
                'server.py', 'exec')

    def test_duplicate_name_rejected(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'dup-server', '--out', str(tmp_path)],
            timeout=60, **SUBPROCESS_KW)
        assert result.returncode == 0
        # 再生成同名 → 报错退出
        again = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'dup-server', '--out', str(tmp_path)],
            timeout=60, **SUBPROCESS_KW)
        assert again.returncode != 0
        assert '已存在' in (again.stderr + again.stdout)


class TestGeneratedProjectRuns:
    """终极自检：在生成的项目里真实跑 pytest（含 MCP 协议冒烟）"""

    def test_generated_project_pytest_passes(self, generated):
        env = {**SUBPROCESS_ENV, 'PYTHONPATH': str(generated / 'src'),
               'PYTHONDONTWRITEBYTECODE': '1'}
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', 'tests/', '-q', '--no-header', '-x'],
            cwd=generated, timeout=180,
            capture_output=True, text=True, encoding='utf-8',
            errors='replace', env=env)
        assert result.returncode == 0, (
            f"生成项目的测试失败:\n{result.stdout[-2000:]}\n{result.stderr[-1000:]}")

    def test_generated_json_tools_work(self, generated):
        """生成的 server impl 可独立调用（不启动 MCP 进程）"""
        result = subprocess.run(
            [sys.executable, '-c',
             'import sys; sys.path.insert(0, "src");'
             'from demo_server.server import _echo_impl;'
             'import json; print(json.loads(_echo_impl("hi"))["echo"])'],
            cwd=generated, timeout=60,
            capture_output=True, text=True, encoding='utf-8',
            errors='replace', env=SUBPROCESS_ENV)
        assert result.returncode == 0 and result.stdout.strip() == 'hi'


def test_template_server_imports_clean():
    """模板 server 本身可编译且 impl 层不依赖 mcp（分层铁律）"""
    src = (REPO / 'template' / 'src' / 'mcp_server_template_pkg' / 'server.py')
    code = src.read_text(encoding='utf-8')
    compile(code, 'server.py', 'exec')
    impl_section = code.split('def _echo_impl')[1].split('@mcp.tool()')[0]
    assert 'import mcp' not in impl_section and 'from mcp' not in impl_section


class TestListExamples:
    """--list-examples 功能（列出模板内置示例工具）"""

    def test_lists_all_examples(self, capsys):
        import contextlib
        import io

        from generator.init_mcp_server import list_examples
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            list_examples()
        out = buf.getvalue()
        for name in ('echo', 'health', 'fetch_quote'):
            assert name in out, f'缺少示例 {name}'

    def test_cli_flag(self):
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--list-examples'],
            capture_output=True, text=True, timeout=60,
            encoding='utf-8', errors='replace', env=SUBPROCESS_ENV)
        assert result.returncode == 0
        assert 'fetch_quote' in result.stdout

    def test_name_not_required_with_flag(self):
        """--list-examples 时不需要 --name（此前的必填约束已放宽）"""
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--list-examples'],
            capture_output=True, text=True, timeout=60,
            encoding='utf-8', errors='replace', env=SUBPROCESS_ENV)
        assert result.returncode == 0


class TestBanner:
    """生成器 --banner 与模板启动横幅"""

    def test_banner_defaults_to_title(self, generated):
        """未传 --banner 时 {{BANNER_TEXT}} 回退为 title"""
        content = (generated / 'src' / 'demo_server' / 'server.py').read_text(
            encoding='utf-8')
        assert 'Demo Server MCP server 启动：Demo Server' in content
        assert '{{BANNER_TEXT}}' not in content

    def test_no_banner_flag_present(self, generated):
        content = (generated / 'src' / 'demo_server' / 'server.py').read_text(
            encoding='utf-8')
        assert '--no-banner' in content

    def test_banner_prints_to_stderr_not_stdout(self):
        """横幅必须打 stderr——stdout 是 JSON-RPC 数据通道（污染帧防线）"""
        tpl = Path(__file__).resolve().parent.parent / (
            'template/src/mcp_server_template_pkg/server.py')
        text = tpl.read_text(encoding='utf-8')
        assert 'file=_sys.stderr' in text
        assert "print('传输 stdio" in text and 'file=_sys.stderr' in text


@pytest.fixture(scope='module')
def multi_author_project(tmp_path_factory):
    """多作者生成（模块级共享，跑一次生成器）"""
    out = tmp_path_factory.mktemp('gen-multi')
    result = subprocess.run(
        [sys.executable, str(GENERATOR), '--name', 'multi-author-server',
         '--title', 'Multi Author Server', '--author', 'alice,bob,carol',
         '--description', '多作者演示', '--out', str(out)],
        timeout=60, **SUBPROCESS_KW)
    assert result.returncode == 0, result.stderr
    return out / 'multi-author-server'


class TestMultiAuthor:
    """--author 逗号分隔多作者（{{AUTHORS_LIST}} 占位符）"""

    def test_authors_array_generated(self, multi_author_project):
        pyproject = (multi_author_project / 'pyproject.toml').read_text(
            encoding='utf-8')
        assert '[{ name = "alice" }, { name = "bob" }, { name = "carol" }]' in pyproject
        assert '{{AUTHORS_LIST}}' not in pyproject

    def test_homepage_uses_first_author(self, multi_author_project):
        """Homepage URL 的 {{AUTHOR}} = 首作者（单数位）"""
        pyproject = (multi_author_project / 'pyproject.toml').read_text(
            encoding='utf-8')
        # PKG_NAME 经 slugify 为下划线形（既有行为）
        assert 'github.com/alice/multi_author_server' in pyproject

    def test_single_author_still_works(self, generated):
        """单作者完全兼容旧写法（authors 数组单对象）"""
        pyproject = (generated / 'pyproject.toml').read_text(encoding='utf-8')
        assert 'authors = [{ name = "tester" }]' in pyproject


class TestDryRun:
    """--dry-run 预览清单：不落盘 + 清单与实际生成一致"""

    def test_dry_run_does_not_create_directory(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'no-ship-server',
             '--out', str(tmp_path), '--dry-run'],
            timeout=60, **SUBPROCESS_KW)
        assert result.returncode == 0
        assert 'DRY-RUN' in result.stdout
        assert '14 个文件' in result.stdout
        assert not (tmp_path / 'no-ship-server').exists()   # 未落盘

    def test_dry_run_matches_actual_generation(self, tmp_path):
        """dry-run 清单与实际生成的文件集合完全一致"""
        import re
        preview_out = tmp_path / 'preview'
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'match-server',
             '--out', str(preview_out), '--dry-run'],
            timeout=60, **SUBPROCESS_KW)
        assert result.returncode == 0
        previewed = set(re.findall(r'^\s{2}(\S+)$', result.stdout, re.M))

        subprocess.run(
            [sys.executable, str(GENERATOR), '--name', 'match-server',
             '--out', str(preview_out)],
            timeout=60, **SUBPROCESS_KW)
        actual = {str(f.relative_to(preview_out / 'match-server'))
                  for f in (preview_out / 'match-server').rglob('*')
                  if f.is_file() and '__pycache__' not in f.parts}
        assert previewed == actual


class TestProjectNameValidation:
    """--name 会被拼进输出路径并成为目录名：路径逃逸必须封死

    此前 `(out / name.strip()).resolve()` 放任任意字符串——`--name ../evil`
    会把整棵项目树写到 out 之外。校验收口在 validate_project_name，
    CLI（parser.error → rc=2）、init_server、preview_files 三处都从它过。
    """

    @pytest.mark.parametrize('bad', [
        '../evil', 'a/b', 'a\b', 'D:/tmp', '..', '.', '/abs',
        'name.', 'CON', 'aux', 'NUL', 'aux.txt', '',
    ])
    def test_rejects_unsafe_names(self, bad):
        from generator.init_mcp_server import validate_project_name
        with pytest.raises(ValueError):
            validate_project_name(bad)

    @pytest.mark.parametrize('good', ['my-awesome-server', 'foo_bar', 'pkg.v2', 'X1'])
    def test_accepts_normal_names(self, good):
        from generator.init_mcp_server import validate_project_name
        assert validate_project_name(good) == good

    def test_escape_name_writes_nothing_outside_out(self, tmp_path):
        """逃逸名在数据层即被拒：out 之外（含父目录）什么都不落盘"""
        from generator.init_mcp_server import init_server
        with pytest.raises(ValueError, match='项目名不合法'):
            init_server('../escape', tmp_path)
        assert not (tmp_path.parent / 'escape').exists()

    def test_cli_rejects_bad_name_rc2_and_writes_nothing(self, tmp_path):
        """CLI 出口契约：不合法名 rc=2 + 中文原因；out 目录保持为空"""
        result = subprocess.run(
            [sys.executable, str(GENERATOR), '--name', '../evil',
             '--out', str(tmp_path)],
            timeout=60, **SUBPROCESS_KW)
        assert result.returncode == 2
        assert '项目名不合法' in result.stderr
        assert list(tmp_path.iterdir()) == []


class TestYearPlaceholder:
    """{{YEAR}}（LICENSE 版权行）：缺省必须是生成当年

    此前写死 '2026'——跨年之后每个新项目的版权年都停在 2026。
    时钟收口在 _current_year（可 monkeypatch 冻结），显式传 year 仍可覆盖。
    """

    def test_defaults_to_generation_year(self, tmp_path, monkeypatch):
        from generator import init_mcp_server as gen
        monkeypatch.setattr(gen, '_current_year', lambda: '2099')
        target = gen.init_server('year-demo', tmp_path)
        license_text = (target / 'LICENSE').read_text(encoding='utf-8')
        assert 'Copyright (c) 2099' in license_text
        assert '{{YEAR}}' not in license_text      # 占位符不允许残留

    def test_explicit_year_still_overrides(self, tmp_path):
        from generator.init_mcp_server import init_server
        target = init_server('year-fixed', tmp_path, year='1999')
        assert 'Copyright (c) 1999' in (target / 'LICENSE').read_text(encoding='utf-8')
