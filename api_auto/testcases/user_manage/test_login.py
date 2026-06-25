# 这个文件编写登录接口测试用例。
# 用例数据来自 data/user_manage/login_data.yaml。

import allure
import pytest

from src.common.assert_util import assert_business_code, assert_not_empty, assert_status_code
from src.common.assert_util import assert_business_code, assert_not_empty, assert_status_code
from src.common.response_mapper import get_message
from src.common.yaml_util import PROJECT_ROOT, load_yaml


def load_login_cases():
    """读取登录测试数据。"""

    cases = load_yaml(PROJECT_ROOT / "data" / "user_manage" / "login_data.yaml")["cases"]
    params = []
    for case in cases:
        marks = [pytest.mark.smoke] if case["case_id"] == "login_success" else []
        params.append(pytest.param(case, marks=marks, id=case["case_id"]))
    return params


@allure.feature("登录模块")
@pytest.mark.login
class TestLogin:
    """登录接口测试类。"""

    @allure.story("登录接口")
    @allure.title("登录接口场景校验")
    @pytest.mark.parametrize("case", load_login_cases())
    def test_login(self, login_api, auth_context, config, case):
        """测试登录接口。"""

        allure.dynamic.title(case["title"])
        if config["env"] not in case.get("envs", []):
            pytest.skip(f"{case['case_id']} 不适用于 {config['env']} 环境")

        with allure.step("准备登录测试数据"):
            expected = case["expected"]

        with allure.step("调用登录接口"):
            response = self._call_login(login_api, auth_context, config, case)

        with allure.step("第一层断言：校验 HTTP 状态码"):
            assert_status_code(response, expected["status_code"])

        with allure.step("第二层断言：校验业务返回码"):
            data = assert_business_code(response, expected["code"])

        with allure.step("第三层断言：校验登录核心业务字段"):
            actual_message = get_message(data)
            assert actual_message == expected["message"]
            if expected["token_required"]:
                assert_not_empty(auth_context["token"], "登录 token")

    def _call_login(self, login_api, auth_context, config, case):
        """根据用例配置调用对应登录方式。"""

        if case["login_method"] == "default_success":
            return auth_context["response"]

        if case["login_method"] == "password":
            return login_api.login(case["username"], case["password"])

        if case["login_method"] == "sms":
            return login_api.sms_login(case["mobile"], case["verify_code"])

        raise ValueError(f"未知登录方式：{case['login_method']}")
