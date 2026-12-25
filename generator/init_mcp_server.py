"""init_mcp_server —— 由 mcp-server-template 生成一个新的 MCP Server 项目。

用法：
    python generator/init_mcp_server.py --name my-awesome-server \
        --title "My Awesome Server" --author kyrenbo \
        --description "一句话描述" --out D:/path/to/output

生成后立即得到：可运行的 FastMCP server + 单元测试 + MCP 协议冒烟测试 + CI。
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / 'template'
# 模板中的物理包目录名，生成时替换为用户包名
TEMPLATE_PKG_DIR = 'mcp_server_template_pkg'

# 模板内置示例工具清单（新增示例工具时同步维护）
EXAMPLES = [
    ('echo', '回显输入文本——最小工具示范（impl/薄壳分层起点）'),
    ('health', '健康检查——server 状态探针'),
    ('fetch_quote', '模拟行情报价——数据获取类工具的三级降级示范'
                    '（命中/结构化错误+hint/故障 fallback）'),
]

# 文本占位符（内容替换）；目录/标识符占位符单独处理
TEXT_PLACEHOLDERS = {
    '{{PKG_NAME}}': None,      # 运行时由 --name 填充
    '{{SERVER_TITLE}}': None,  # --title
    '{{AUTHOR}}': None,        # --author（首作者，Homepage URL 用）
    '{{AUTHORS_LIST}}': None,  # --author 逗号分隔生成的 TOML authors 数组
    '{{YEAR}}': None,          # 当前年份
    '{{DESCRIPTION}}': None,   # --description
    '{{BANNER_TEXT}}': None,   # --banner（server 启动横幅副文本）
}


def _toml_authors(author: str) -> str:
    """逗号分隔作者串 → TOML authors 数组字面量（单作者完全兼容旧写法）"""
    names = [a.strip() for a in author.split(',') if a.strip()]
    return '[' + ', '.join(f'{{ name = "{n}" }}' for n in names) + ']'


def _current_year() -> str:
    """{{YEAR}} 的缺省值：生成当年的年份字符串（测试可 monkeypatch 冻结）"""
    return str(date.today().year)


# 项目名的合法形态：字母/数字开头，仅含字母/数字/连字符/下划线/点。
# --name 会被拼进输出路径并成为目录名——放任任意字符串等于把
# `--name ../evil`、绝对路径、`a/b` 直接写穿 out 边界（路径逃逸）。
_PROJECT_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]*$')
# Windows 保留设备名（大小写不限，取首个点之前的部分比对；在 Windows 上
# 建这些目录会被系统静默劫持到设备或直接失败）
_WINDOWS_RESERVED = {'CON', 'PRN', 'AUX', 'NUL',
                     *(f'COM{i}' for i in range(1, 10)),
                     *(f'LPT{i}' for i in range(1, 10))}


def validate_project_name(name: str) -> str:
    """校验项目名并返回 strip 后的合法形态；不合法抛 ValueError。

    CLI 层把它转成 parser.error（rc=2 + 中文提示）；init_server /
    preview_files 都从这里过——堵住路径逃逸的唯一起点。
    """
    cleaned = (name or '').strip()
    if not _PROJECT_NAME_RE.match(cleaned):
        raise ValueError(
            f'项目名不合法: {name!r}——仅允许字母/数字/连字符/下划线/点，'
            '以字母或数字开头，不含路径分隔符')
    if cleaned.endswith('.'):
        raise ValueError(f'项目名不合法: {name!r}——不能以点结尾（Windows 目录名限制）')
    if cleaned.split('.')[0].upper() in _WINDOWS_RESERVED:
        raise ValueError(f'项目名不合法: {name!r}——是 Windows 保留设备名')
    return cleaned


def slugify(name: str) -> str:
    """仓库名 → 合法 Python 包名（小写、下划线）"""
    pkg = re.sub(r'[^a-z0-9_]+', '_', name.strip().lower()).strip('_')
    if not pkg or pkg[0].isdigit():
        pkg = f'_{pkg}' if pkg else 'mcp_server'
    return pkg


def render_text(text: str, placeholders: dict) -> str:
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text


def init_server(name: str, out: Path, author: str = 'your-name',
                title: str = '', description: str = 'An MCP server',
                year: str | None = None, banner: str = '') -> Path:
    """生成一个新 MCP server 项目到 out 目录。

    Args:
        year: {{YEAR}} 占位符的值（LICENSE 版权年）；缺省取生成当年
        banner: server 启动横幅副文本（空则回退 title）

    Returns:
        生成的项目根目录
    """
    if not TEMPLATE_DIR.is_dir():
        raise FileNotFoundError(f'模板目录不存在: {TEMPLATE_DIR}')
    name = validate_project_name(name)

    pkg = slugify(name)
    title = title or name
    placeholders = {
        '{{PKG_NAME}}': pkg,
        '{{SERVER_TITLE}}': title,
        '{{AUTHOR}}': author.split(',')[0].strip() if ',' in author else author,
        '{{AUTHORS_LIST}}': _toml_authors(author),
        '{{YEAR}}': year or _current_year(),
        '{{DESCRIPTION}}': description,
        '{{BANNER_TEXT}}': banner or title,
    }

    # 项目目录保持用户输入的命名形式（如连字符仓库名），src 包名用合法标识符。
    # 双保险：校验之外再确认目标就在 out 的直接下一层（不动 out 外任何路径）
    target = (out / name).resolve()
    if target.parent != Path(out).resolve():
        raise ValueError(f'目标目录越界: {target}（必须在 {out} 的直接下一层）')
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f'目标目录已存在且非空: {target}')

    copied = 0
    for src, rel in _iter_template_files():
        # 物理包目录名 → 用户包名；文本占位符 → 用户值
        parts = [pkg if part == TEMPLATE_PKG_DIR else part for part in rel.parts]
        dest = target.joinpath(*parts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render_text(src.read_text(encoding='utf-8'), placeholders),
                        encoding='utf-8', newline='\n')
        copied += 1

    if copied == 0:
        raise RuntimeError('模板目录为空，生成失败')
    return target


def _iter_template_files():
    """遍历模板文件（跳过目录与编译缓存），yield (绝对路径, 相对路径)"""
    for src in sorted(TEMPLATE_DIR.rglob('*')):
        rel = src.relative_to(TEMPLATE_DIR)
        if src.is_dir():
            continue
        # 防御：跳过编译缓存等非模板产物（py_compile 意外生成会污染模板）
        if '__pycache__' in rel.parts or src.suffix == '.pyc':
            continue
        yield src, rel


def preview_files(name: str, out: Path) -> list[Path]:
    """--dry-run 数据层：返回将要生成的文件清单（相对路径，不落盘）"""
    name = validate_project_name(name)
    pkg = slugify(name)
    target = (out / name).resolve()
    files = []
    for _, rel in _iter_template_files():
        parts = [pkg if part == TEMPLATE_PKG_DIR else part for part in rel.parts]
        files.append(target.joinpath(*parts).relative_to(target))
    return files


def list_examples() -> None:
    """打印模板内置的示例工具清单"""
    print('模板内置示例工具：')
    print()
    for name, desc in EXAMPLES:
        print(f'  {name:<14} {desc}')
    print()
    print('生成项目后以上工具开箱可用；真实业务请替换 impl 层逻辑。')


def main() -> None:
    # Windows 控制台默认 GBK，无法编码 emoji/部分中文 → 强制 UTF-8
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(
        description='由 mcp-server-template 生成一个 FastMCP server 项目')
    parser.add_argument('--list-examples', action='store_true',
                        help='列出模板内置的示例工具后退出')
    parser.add_argument('--name', required=False,
                        help='项目名（英文/数字/连字符，如 my-awesome-server）')
    parser.add_argument('--title', default='',
                        help='显示名（默认同 --name）')
    parser.add_argument('--author', default='your-name', help='作者名')
    parser.add_argument('--description', default='An MCP server built from mcp-server-template',
                        help='一句话描述')
    parser.add_argument('--dry-run', action='store_true',
                        help='预览将生成的文件清单，不落盘')
    parser.add_argument('--banner', default='',
                        help='server 启动横幅副文本（默认用 --title）')
    parser.add_argument('--out', default='.', help='输出目录（默认当前目录）')
    args = parser.parse_args()

    if args.list_examples:
        list_examples()
        return

    if not args.name:
        parser.error('--name 必填（或使用 --list-examples 查看示例）')

    try:
        args.name = validate_project_name(args.name)
    except ValueError as e:
        parser.error(str(e))   # rc=2，错误信息附在 usage 之后

    if args.dry_run:
        files = preview_files(args.name, Path(args.out))
        print(f'[DRY-RUN] 将生成 {len(files)} 个文件到 {Path(args.out) / args.name}:')
        for rel in files:
            print(f'  {rel}')
        print('未落盘。去掉 --dry-run 以实际生成。')
        return

    target = init_server(args.name, Path(args.out), author=args.author,
                         title=args.title, description=args.description,
                         banner=args.banner)
    print(f'[OK] 已生成: {target}')
    print('   下一步:')
    print(f'   cd {target.name}')
    print('   pip install -e .[dev] && pytest')


if __name__ == '__main__':
    main()
