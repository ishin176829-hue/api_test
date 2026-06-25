# 这个文件存放用户管理模块专属 fixture。

import allure
import pytest

from src.api.user_manage.user_api import UserAPI
from src.common.assert_util import assert_business_code, assert_status_code
from src.common.response_mapper import get_result_item


@pytest.fixture(scope="session")
def user_api(http_client, config):
    """创建用户接口业务对象。"""

    return UserAPI(config["api_path"])


@pytest.fixture
def user_profile_data_guard(user_api, auth_headers, logger):
    """保存当前用户资料快照，并在用例结束后恢复。"""

    snapshot = None
    with allure.step("准备用户用例数据：保存当前用户资料快照"):
        response = user_api.get_current_user(auth_headers)
        assert_status_code(response, 200)
        data = assert_business_code(response, "0")
        snapshot = get_result_item(data).copy()

    yield snapshot

    if not snapshot:
        return

    with allure.step("清理用户用例数据：恢复修改前的用户资料"):
        restore_payload = {
            "nickname": snapshot.get("nickname"),
            "phone": snapshot.get("phone"),
        }
        response = user_api.update_current_user(auth_headers, restore_payload)
        try:
            assert_status_code(response, 200)
            assert_business_code(response, "0")
        except AssertionError:
            logger.exception("恢复用户资料失败：%s", response.text[:500])
            raise
