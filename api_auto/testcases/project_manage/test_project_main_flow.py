# 这个文件编写“剧梦主流程”的接口自动化测试用例。
# 当前覆盖项目创建和角色创建相关主流程。
# 由于当前项目管理模块暂未提供修改项目接口，P0 闭环按“创建 -> 查询 -> fixture 删除清理”实现。

import allure
import pytest

from src.common.assert_util import assert_business_code, assert_not_empty, assert_status_code
from src.common.response_mapper import get_project, get_role, get_role_list
from src.common.yaml_util import PROJECT_ROOT, load_yaml


def load_main_flow_cases():
    """读取主流程测试数据。"""

    return load_yaml(PROJECT_ROOT / "data" / "project_manage" / "project_main_flow_data.yaml")["cases"]


def load_cases_by_flow(flow_type: str):
    """按主流程类型读取测试数据。"""

    cases = [case for case in load_main_flow_cases() if case["flow_type"] == flow_type]
    return [pytest.param(case, marks=pytest.mark.smoke, id=case["case_id"]) for case in cases]


def assert_project_matches_expected(project: dict, project_name: str, expected_fields: dict) -> None:
    """校验项目详情与创建入参及预期字段一致。"""

    assert project.get("name") == project_name
    for field_name, expected_value in expected_fields.items():
        assert field_name in project, f"项目字段 {field_name} 不存在"
        assert project.get(field_name) == expected_value


def assert_role_matches_expected(role: dict, expected_fields: dict) -> None:
    """校验角色核心字段与测试数据一致。"""

    for field_name, expected_value in expected_fields.items():
        assert role.get(field_name) == expected_value


@allure.feature("项目模块")
@pytest.mark.project
class TestProjectMainFlow:
    """剧梦项目主流程测试类。"""

    @allure.story("创建剧本模式项目")
    @allure.title("创建剧本模式项目主流程")
    @pytest.mark.parametrize("case", load_cases_by_flow("drama_project"))
    def test_create_drama_project_main_flow(self, project_api, auth_headers, config, case, drama_project_data):
        """测试创建剧本模式项目主流程。"""

        allure.dynamic.title(case["title"])
        expected = case["expected"]

        with allure.step("读取夹具准备好的项目请求数据"):
            project_name = drama_project_data["project_name"]
            payload = drama_project_data["payload"]

        with allure.step("调用创建剧本模式项目接口"):
            create_response = project_api.create_drama_project(auth_headers, payload)

        with allure.step("第一层断言：校验创建接口 HTTP 状态码"):
            assert_status_code(create_response, expected["status_code"])

        with allure.step("第二层断言：校验创建接口业务返回码"):
            assert_business_code(create_response, expected["code"])

        with allure.step("第三层断言：校验创建响应核心业务字段"):
            created_project = get_project(create_response)
            project_id = created_project["id"]
            drama_project_data["register_project"](project_id)
            assert created_project.get("name") == project_name
            assert_project_matches_expected(created_project, project_name, expected.get("project_fields", {}))

        with allure.step("调用项目详情接口查询刚创建的项目"):
            info_response = project_api.get_project_info(auth_headers, project_id)

        with allure.step("第一层断言：校验详情接口 HTTP 状态码"):
            assert_status_code(info_response, expected["status_code"])

        with allure.step("第二层断言：校验详情接口业务返回码"):
            assert_business_code(info_response, expected["code"])

        with allure.step("第三层断言：校验项目详情核心业务字段"):
            project_info = get_project(info_response)
            assert project_info["id"] == project_id
            assert_project_matches_expected(project_info, project_name, expected.get("project_fields", {}))

    @allure.story("创建自由模式项目")
    @allure.title("创建自由模式项目主流程")
    @pytest.mark.parametrize("case", load_cases_by_flow("free_project"))
    def test_create_free_project_main_flow(self, project_api, auth_headers, config, case, free_project_data):
        """测试创建自由模式项目主流程。"""

        allure.dynamic.title(case["title"])
        expected = case["expected"]

        with allure.step("读取夹具准备好的自由模式项目请求数据"):
            project_name = free_project_data["project_name"]
            payload = free_project_data["payload"]

        with allure.step("调用创建自由模式项目接口"):
            create_response = project_api.create_free_project(auth_headers, payload)

        with allure.step("第一层断言：校验创建接口 HTTP 状态码"):
            assert_status_code(create_response, expected["status_code"])

        with allure.step("第二层断言：校验创建接口业务返回码"):
            assert_business_code(create_response, expected["code"])

        with allure.step("第三层断言：校验创建响应核心业务字段"):
            created_project = get_project(create_response)
            project_id = created_project["id"]
            free_project_data["register_project"](project_id)

        with allure.step("调用项目详情接口查询刚创建的自由模式项目"):
            info_response = project_api.get_project_info(auth_headers, project_id)

        with allure.step("第一层断言：校验详情接口 HTTP 状态码"):
            assert_status_code(info_response, expected["status_code"])

        with allure.step("第二层断言：校验详情接口业务返回码"):
            assert_business_code(info_response, expected["code"])

        with allure.step("第三层断言：校验项目详情核心业务字段"):
            project_info = get_project(info_response)
            assert project_info["id"] == project_id
            assert_project_matches_expected(project_info, project_name, expected.get("project_fields", {}))

    @allure.story("自由模式项目角色")
    @allure.title("自由模式项目新增角色")
    @pytest.mark.parametrize("case", load_cases_by_flow("free_project_role"))
    def test_create_free_project_role(self, project_api, auth_headers, config, case, free_project_role_data):
        """测试自由模式项目新增角色。"""

        allure.dynamic.title(case["title"])
        expected = case["expected"]

        with allure.step("调用创建角色接口"):
            create_response = project_api.create_project_library_with_images(
                auth_headers,
                free_project_role_data["role_payload"],
            )

        with allure.step("第一层断言：校验创建角色接口 HTTP 状态码"):
            assert_status_code(create_response, expected["status_code"])

        with allure.step("第二层断言：校验创建角色接口业务返回码"):
            assert_business_code(create_response, expected["code"])

        with allure.step("第三层断言：校验创建角色响应核心业务字段"):
            created_role = get_role(create_response)
            role_id = created_role["id"]
            if "imageIds" in created_role:
                assert_not_empty(created_role["imageIds"], "角色形象 ID")

        with allure.step("调用角色列表接口查询刚创建的角色"):
            list_response = project_api.list_project_library(auth_headers, free_project_role_data["list_payload"])

        with allure.step("第一层断言：校验角色列表接口 HTTP 状态码"):
            assert_status_code(list_response, expected["status_code"])

        with allure.step("第二层断言：校验角色列表接口业务返回码"):
            assert_business_code(list_response, expected["code"])

        with allure.step("第三层断言：校验角色列表核心业务字段"):
            role_items = get_role_list(list_response)
            matched_roles = [role for role in role_items if role["id"] == role_id]
            assert_not_empty(matched_roles, "角色列表中的新增角色")
            assert_role_matches_expected(matched_roles[0], expected["role_fields"])
