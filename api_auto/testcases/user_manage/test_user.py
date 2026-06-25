# 这个文件编写用户接口测试用例。
# 示例覆盖：获取当前用户、修改当前用户资料、无效鉴权访问。

import allure
import pytest

from src.common.assert_util import assert_business_code, assert_json_value, assert_status_code
from src.common.yaml_util import PROJECT_ROOT, load_yaml


def load_user_data():
    """读取用户接口 YAML 测试数据。"""

    return load_yaml(PROJECT_ROOT / "data" / "user_manage" / "user_data.yaml")


def load_update_cases():
    """读取用户资料修改用例数据。"""

    return load_user_data()["update_cases"]


def load_invalid_auth_cases():
    """读取用户接口鉴权异常用例数据。"""

    return load_user_data()["invalid_auth_cases"]


@allure.feature("用户模块")
@pytest.mark.user
@pytest.mark.mock_only
class TestUser:
    """用户接口测试类。"""

    @allure.story("获取当前用户")
    @allure.title("获取当前用户成功")
    @pytest.mark.smoke
    def test_get_current_user(self, user_api, auth_headers):
        """测试获取当前用户信息。"""

        expected = load_user_data()["get_current_user"]["expected"]

        with allure.step("调用获取当前用户接口"):
            response = user_api.get_current_user(auth_headers)

        with allure.step("第一层断言：校验 HTTP 状态码"):
            assert_status_code(response, expected["status_code"])

        with allure.step("第二层断言：校验业务返回码"):
            assert_business_code(response, expected["code"])

        with allure.step("第三层断言：校验用户核心字段"):
            assert_json_value(response, "result.item.id", expected["user_id"])

    @allure.story("修改当前用户")
    @allure.title("修改当前用户资料场景校验")
    @pytest.mark.parametrize("case", load_update_cases(), ids=lambda case: case["case_id"])
    def test_update_current_user_profile(self, user_api, auth_headers, user_profile_data_guard, case):
        """测试修改当前用户资料。"""

        allure.dynamic.title(case["title"])
        expected = case["expected"]

        with allure.step("调用修改当前用户资料接口"):
            response = user_api.update_current_user(auth_headers, case["payload"])

        with allure.step("第一层断言：校验 HTTP 状态码"):
            assert_status_code(response, expected["status_code"])

        with allure.step("第二层断言：校验业务返回码"):
            assert_business_code(response, expected["code"])

        with allure.step("第三层断言：校验用户资料核心字段"):
            for path, expected_value in expected.get("fields", {}).items():
                assert_json_value(response, path, expected_value)

    @allure.story("用户鉴权")
    @allure.title("无效 token 获取当前用户时返回未授权")
    @pytest.mark.parametrize("case", load_invalid_auth_cases(), ids=lambda case: case["case_id"])
    def test_get_current_user_invalid_auth(self, user_api, case):
        """测试无效 token 访问用户接口。"""

        allure.dynamic.title(case["title"])
        expected = case["expected"]

        with allure.step("使用无效 token 调用获取当前用户接口"):
            response = user_api.get_current_user(case["headers"])

        with allure.step("第一层断言：校验 HTTP 状态码"):
            assert_status_code(response, expected["status_code"])

        with allure.step("第二层断言：校验业务返回码"):
            assert_business_code(response, expected["code"])
