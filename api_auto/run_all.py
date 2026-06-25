# 这个文件是一键运行入口。
# 平时可以直接执行 python run_all.py，不用每次手写 pytest 参数。

import importlib.util
import sys
from pathlib import Path

import pytest


# PROJECT_ROOT 表示 api_auto 项目根目录。
PROJECT_ROOT = Path(__file__).resolve().parent


def plugin_available(module_name: str) -> bool:
    """判断某个 pytest 插件是否已经安装。"""

    # find_spec 找得到模块就说明当前 Python 环境可以 import 它。
    return importlib.util.find_spec(module_name) is not None


def main() -> int:
    """组装 pytest 参数并启动测试。"""

    # 报告目录不存在时自动创建，路径统一保持为项目内相对目录。
    (PROJECT_ROOT / "reports" / "allure-raw").mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "reports" / "html").mkdir(parents=True, exist_ok=True)

    # -s 表示显示测试运行过程中的 print/log 输出。
    # testcases 表示只运行 testcases 目录下的测试用例。
    args = ["-s", "testcases"]

    # 如果安装了 allure-pytest，就生成 Allure 原始结果。
    if plugin_available("allure_pytest"):
        args.extend(["--alluredir=reports/allure-raw", "--clean-alluredir"])

    # 如果安装了 pytest-rerunfailures，失败用例默认重跑一次。
    if plugin_available("pytest_rerunfailures"):
        args.extend(["--reruns", "1"])

    # 如果安装了 pytest-html，就生成 HTML 报告。
    if plugin_available("pytest_html"):
        args.extend(["--html=reports/html/report.html", "--self-contained-html"])

    # 支持用户在命令后面继续追加 pytest 参数，例如 python run_all.py -m smoke。
    args.extend(sys.argv[1:])

    # 调用 pytest.main 开始执行测试，并返回退出码。
    return pytest.main(args)


# 只有直接运行 python run_all.py 时，才会执行 main()。
# 如果这个文件被其他模块 import，不会自动运行测试。
if __name__ == "__main__":
    sys.exit(main())
