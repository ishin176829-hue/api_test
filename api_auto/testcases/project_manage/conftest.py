# 这个文件存放项目管理模块专属 fixture。

import time

import allure
import pytest

from src.api.project_manage.project_api import ProjectAPI
from src.common.assert_util import assert_business_code, assert_not_empty, assert_status_code
from src.common.response_mapper import get_first_model_eid, get_project


@pytest.fixture(scope="session")
def project_api(http_client, config):
    """创建项目接口业务对象。"""

    return ProjectAPI(config["api_path"])


@pytest.fixture
def drama_project_data(project_api, auth_headers, config, logger, case):
    """准备剧本模式项目测试数据，并在用例结束后清理创建出的项目。"""

    created_project_ids: list[int] = []

    with allure.step("准备项目用例数据：查询模型并组装创建项目参数"):
        image_models_response = project_api.list_image_models(auth_headers)
        assert_status_code(image_models_response, 200)
        assert_business_code(image_models_response, "0")
        pic_model_eid = get_first_model_eid(image_models_response, "图片")

        video_models_response = project_api.list_video_models(auth_headers)
        assert_status_code(video_models_response, 200)
        assert_business_code(video_models_response, "0")
        video_model_eid = get_first_model_eid(video_models_response, "视频")
        project_name = build_project_name(case)
        payload = {
            "name": project_name,
            "proportion": case["project"]["proportion"],
            "picLLM": pic_model_eid,
            "videoLLM": video_model_eid,
            "resolution": case["project"]["resolution"],
            "videoAudioConfig": case["project"]["video_audio_config"],
            "modeType": case["project"]["mode_type"],
        }

    def register_project(project_id: int) -> None:
        """登记本用例创建出的项目 ID，供 teardown 自动清理。"""

        if project_id not in created_project_ids:
            created_project_ids.append(project_id)

    yield {
        "project_name": project_name,
        "payload": payload,
        "register_project": register_project,
    }

    cleanup_registered_projects(project_api, auth_headers, config, logger, created_project_ids)


@pytest.fixture
def free_project_data(project_api, auth_headers, config, logger, case):
    """准备自由模式项目测试数据，并在用例结束后清理创建出的项目。"""

    created_project_ids: list[int] = []

    with allure.step("准备自由模式项目用例数据：组装创建项目参数"):
        project_name = build_project_name(case)
        payload = {
            "name": project_name,
            "proportion": case["project"]["proportion"],
        }

    def register_project(project_id: int) -> None:
        """登记本用例创建出的项目 ID，供 teardown 自动清理。"""

        if project_id not in created_project_ids:
            created_project_ids.append(project_id)

    yield {
        "project_name": project_name,
        "payload": payload,
        "register_project": register_project,
    }

    cleanup_registered_projects(project_api, auth_headers, config, logger, created_project_ids)


@pytest.fixture
def free_project_role_data(project_api, auth_headers, config, logger, case):
    """准备自由模式角色用例数据，并在用例结束后清理项目及其角色数据。"""

    created_project_ids: list[int] = []

    with allure.step("准备角色用例数据：创建自由模式项目"):
        project_name = build_project_name(case)
        project_payload = {
            "name": project_name,
            "proportion": case["project"]["proportion"],
        }
        create_project_response = project_api.create_free_project(auth_headers, project_payload)
        assert_status_code(create_project_response, case["expected"]["status_code"])
        assert_business_code(create_project_response, case["expected"]["code"])
        project = get_project(create_project_response)
        project_id = project["id"]
        created_project_ids.append(project_id)

    with allure.step("准备角色用例数据：组装创建角色参数"):
        role = case["role"]
        image = role["image"]
        role_payload = {
            "projectId": project_id,
            "name": role["name"],
            "type": role["type"],
            "gender": role["gender"],
            "ageGroup": role["age_group"],
            "voiceId": role["voice_id"],
            "description": role["description"],
            "images": [
                {
                    "name": image["name"],
                    "prompt": image["prompt"],
                    "description": image["description"],
                    "useModel": image["use_model"],
                    "artStyleId": image["art_style_id"],
                    "proportion": image["proportion"],
                }
            ],
        }
        list_payload = {
            "projectId": project_id,
            "type": role["type"],
        }

    yield {
        "project_id": project_id,
        "project_name": project_name,
        "role_payload": role_payload,
        "list_payload": list_payload,
    }

    cleanup_registered_projects(project_api, auth_headers, config, logger, created_project_ids)


def build_project_name(case: dict) -> str:
    """根据用例数据生成项目名称。"""

    base_name = case["project"]["base_name"]
    if case["project"].get("unique_suffix", False):
        return f"{base_name}-自动化{time.strftime('%Y%m%d%H%M%S')}"
    return base_name


def cleanup_registered_projects(
    project_api: ProjectAPI,
    auth_headers: dict[str, str],
    config: dict,
    logger,
    project_ids: list[int],
) -> None:
    """清理本用例登记过的项目数据。"""

    cleanup_config = config.get("cleanup", {})
    if not cleanup_config.get("enabled", True):
        logger.info("测试数据清理已关闭，跳过项目清理：%s", project_ids)
        return

    cleanup_errors = []
    for project_id in reversed(project_ids):
        with allure.step(f"清理项目用例数据：删除项目 {project_id}"):
            response = project_api.delete_project(auth_headers, project_id)
            try:
                assert_status_code(response, 200)
                assert_business_code(response, "0")
            except AssertionError as exc:
                error_message = f"删除项目 {project_id} 失败：{response.text[:500]}"
                logger.error(error_message)
                cleanup_errors.append(f"{error_message}；{exc}")

    if cleanup_errors and cleanup_config.get("fail_on_error", True):
        raise AssertionError("\n".join(cleanup_errors))
