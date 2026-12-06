"""确保仓库根目录在 sys.path 上。

tests/test_generator.py 直接 `from generator.init_mcp_server import ...` 导入根目录的
generator/ 包。裸 `pytest` 入口（CI 用法）不像 `python -m pytest` 那样把 CWD 加进
sys.path，导致 ModuleNotFoundError——pytest 会把 conftest.py 所在目录插入 sys.path，
放在根目录这一份即可两种调用方式都兼容。
"""
