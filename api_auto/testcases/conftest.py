# conftest.py 是 pytest 的全局配置文件。
# 这里定义的 fixture 可以被 testcases/ 目录下所有测试用例直接使用。

import os
import time

import pytest

from src.api.user_manage.login_api import LoginAPI
from src.common.assert_util import assert_business_code, assert_not_empty, assert_status_code
from src.common.http_client import http
from src.common.logger import setup_logger
from src.common.response_mapper import get_refresh_token, get_result_item
from src.common.yaml_util import load_config
from src.mock.transport import MOCK_TOKEN, MockTransport


def pytest_addoption(parser):
    """新增 pytest 命令行参数。"""

    parser.addoption("--env", action="store", default=None, help="Runtime env from config/config.yaml")


def pytest_collection_modifyitems(config, items):
    """根据运行环境动态跳过只适合 mock 的示例用例。"""

    run_env = config.getoption("--env") or os.getenv("RUN_ENV") or load_config().get("env", "mock")

    if run_env != "mock":
        skip_mock_only = pytest.mark.skip(reason="mock 示例用例仅在 --env mock 时运行")
        for item in items:
            if "mock_only" in item.keywords:
                item.add_marker(skip_mock_only)


@pytest.fixture(scope="session")
def config(pytestconfig):
    """读取本次测试使用的完整配置。"""

    return load_config(pytestconfig.getoption("--env"))


@pytest.fixture(scope="session")
def logger(config):
    """创建全局日志对象。"""

    logging_config = config.get("logging", {})
    return setup_logger(
        level=logging_config.get("level", "INFO"),
        file_name=logging_config.get("file_name", "api_auto_{date}.log"),
    )


@pytest.fixture(scope="session")
def http_client(config, logger):
    """创建统一 HTTP 客户端。"""

    transport = None
    if config["env"] == "mock":
        account = config["accounts"]["default"]
        transport = MockTransport(
            username=account["username"],
            password=account["password"],
            token=MOCK_TOKEN,
            auth_config=config.get("auth", {}),
        )

    http.configure(
        base_url=config["base_url"],
        timeout=config.get("timeout", 10),
        verify_ssl=config.get("verify_ssl", True),
        logger=logger,
        transport=transport,
    )
    return http


@pytest.fixture(scope="session")
def login_api(http_client, config):
    """创建登录接口业务对象。"""

    return LoginAPI(config["api_path"])


@pytest.fixture(scope="session")
def auth_context(login_api, config):
    """登录一次并保存登录响应和 token，供登录用例和业务用例共同复用。"""

    account = config["accounts"]["default"]

    if config["env"] == "mock":
        response = login_api.login(account["username"], account["password"])
    else:
        response = login_by_config(login_api, account, config)

    assert response.status_code == 200, response.text
    token = get_refresh_token(response)
    assert_not_empty(token, "auth token")
    return {"response": response, "token": token}


@pytest.fixture(scope="session")
def auth_headers(config, auth_context):
    """统一生成鉴权请求头，供业务用例注入使用。"""

    return build_auth_headers(config, auth_context["token"])


def login_by_config(login_api: LoginAPI, account: dict, config: dict):
    """根据配置完成真实环境登录链路。"""

    login_config = config.get("login", {})
    use_verify_token = login_config.get("use_verify_token", False)

    if not use_verify_token:
        return login_api.sms_login(account["mobile"], account["verify_code"])

    verify_response = login_api.get_verify_code(account["mobile"])
    retry_on_limit = login_config.get("retry_on_verify_code_limit", True)
    if retry_on_limit and is_verify_code_limited(verify_response):
        time.sleep(login_config.get("verify_code_retry_seconds", 65))
        verify_response = login_api.get_verify_code(account["mobile"])

    assert_status_code(verify_response, 200)
    verify_data = assert_business_code(verify_response, "0")
    verify_token = get_result_item(verify_data)["verifyToken"]
    return login_api.sms_login(account["mobile"], account["verify_code"], verify_token)


def is_verify_code_limited(response) -> bool:
    """判断获取验证码接口是否触发频率限制。"""

    try:
        data = response.json()
    except ValueError:
        return False
    return str(data.get("code")) != "0" and "频繁" in str(data.get("msg", ""))


def build_auth_headers(config: dict, token: str) -> dict[str, str]:
    """根据配置生成鉴权请求头。"""

    auth_config = config.get("auth", {})
    header_name = auth_config.get("token_header", "Authorization")
    token_prefix = auth_config.get("token_prefix", "Bearer")
    token_value = f"{token_prefix} {token}".strip() if token_prefix else token
    return {header_name: token_value}
