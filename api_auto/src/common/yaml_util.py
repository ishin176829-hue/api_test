# 这个文件负责读取配置文件和测试数据。
# 目前支持 YAML 和 CSV，也会把 ${变量名} 自动替换成 .env 里的真实值。

import csv
import os
import re
from pathlib import Path
from typing import Any

import yaml

# 优先使用 python-dotenv 读取 config/.env。
# 如果用户还没安装依赖，就使用下面这个简化版 load_dotenv 兜底，避免框架完全不可读。
try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependency fallback for fresh systems
    def load_dotenv(dotenv_path: Path | str) -> None:
        # 把传入的路径转换成 Path 对象，方便判断文件是否存在和读取内容。
        path = Path(dotenv_path)
        if not path.exists():
            return

        # 逐行读取 .env，支持最常见的 KEY=VALUE 写法。
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


# PROJECT_ROOT 表示 api_auto 项目的根目录。
# 当前文件路径是 src/common/yaml_util.py，所以 parents[2] 就是 api_auto。
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# ENV_PATTERN 用来识别 ${API_USERNAME} 这种变量占位符。
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _load_local_env() -> None:
    """读取 config/.env，把账号、密码、密钥等本地变量加载到环境变量中。"""

    load_dotenv(PROJECT_ROOT / "config" / ".env")


def resolve_env_vars(value: Any) -> Any:
    """递归替换数据中的 ${变量名}。

    举例：
    username: ${API_USERNAME}
    会被替换成 .env 中 API_USERNAME 对应的值。
    """

    # 字符串：直接查找 ${变量名} 并替换。
    if isinstance(value, str):
        return ENV_PATTERN.sub(lambda match: os.getenv(match.group(1), ""), value)

    # 列表：对列表中每一项继续替换。
    if isinstance(value, list):
        return [resolve_env_vars(item) for item in value]

    # 字典：对字典中每个 value 继续替换，key 不变。
    if isinstance(value, dict):
        return {key: resolve_env_vars(item) for key, item in value.items()}

    # 数字、布尔值、None 等其他类型不需要替换，原样返回。
    return value


def load_yaml(file_path: str | Path) -> Any:
    """读取 YAML 文件，并自动完成环境变量替换。"""

    # 先读取本地 .env，保证后面替换 ${变量名} 时能找到值。
    _load_local_env()

    # 使用 utf-8 读取 YAML，避免中文注释或中文数据乱码。
    path = Path(file_path)
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}

    # 返回前统一替换 ${变量名}。
    return resolve_env_vars(data)


def load_config(env: str | None = None) -> dict[str, Any]:
    """读取框架总配置，并合并当前环境的配置。

    env 的优先级：
    1. 命令行传入的 --env
    2. 系统环境变量 RUN_ENV
    3. config.yaml 里的 env
    """

    # 读取完整 config.yaml。
    config = load_yaml(PROJECT_ROOT / "config" / "config.yaml")

    # 选择本次运行环境，例如 mock、test、prod。
    run_env = env or os.getenv("RUN_ENV") or config.get("env", "mock")

    # environments 里保存了每个环境自己的 base_url、timeout 等配置。
    environments = config.get("environments", {})
    if run_env not in environments:
        available = ", ".join(sorted(environments))
        raise KeyError(f"Unknown env '{run_env}'. Available envs: {available}")

    # 复制一份总配置，再把当前环境配置覆盖进去。
    # 这样使用方可以直接 config["base_url"]，不用写 config["environments"]["mock"]["base_url"]。
    merged = dict(config)
    merged.update(environments[run_env])
    merged["env"] = run_env

    return merged


def load_csv(file_path: str | Path) -> list[dict[str, str]]:
    """读取 CSV 测试数据。

    说明：为了能在 CSV 里写中文说明，本方法会跳过 # 开头的注释行。
    """

    path = Path(file_path)
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        # utf-8-sig 可以兼容 Excel 保存 CSV 时可能带上的 BOM。
        rows = (line for line in file if not line.lstrip().startswith("#"))
        return list(csv.DictReader(rows))
