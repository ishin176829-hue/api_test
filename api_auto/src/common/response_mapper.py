# 剧梦网关统一响应解析。
# 本项目约定所有业务接口（含 mock）使用同一响应信封，不做多路径 fallback。
#
# 成功响应：
#   { "code": "0", "msg": "...", "result": { "item": {...} } }
#   { "code": "0", "msg": "...", "result": { "items": [...] } }
#
# 实体约定：
#   - 项目对象固定在 result.item.project，主键字段为 id
#   - 角色对象固定在 result.item，主键字段为 id
#   - 登录 token 固定在 result.item.refreshToken

from typing import Any

import requests

from src.common.assert_util import assert_not_empty, response_json


class ResponseStructureError(AssertionError):
    """响应结构与项目约定不一致时抛出。"""


def get_message(data: dict[str, Any]) -> str:
    """读取顶层 msg 字段。"""

    if "msg" not in data:
        raise ResponseStructureError("响应缺少 msg 字段")
    return str(data["msg"])


def get_result(data: dict[str, Any]) -> dict[str, Any]:
    """读取顶层 result 对象。"""

    result = data.get("result")
    if not isinstance(result, dict):
        raise ResponseStructureError("响应缺少 result 对象")
    return result


def get_result_item(data: dict[str, Any]) -> dict[str, Any]:
    """读取 result.item 对象。"""

    item = get_result(data).get("item")
    if not isinstance(item, dict):
        raise ResponseStructureError("响应缺少 result.item 对象")
    return item


def get_result_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """读取 result.items 列表。"""

    items = get_result(data).get("items")
    if not isinstance(items, list):
        raise ResponseStructureError("响应缺少 result.items 列表")
    return items


def get_refresh_token(response: requests.Response) -> str:
    """从登录响应中读取 refreshToken。"""

    token = get_result_item(response_json(response)).get("refreshToken")
    assert_not_empty(token, "refreshToken")
    return str(token)


def get_project(response: requests.Response) -> dict[str, Any]:
    """从项目相关响应中读取 project 对象。"""

    project = get_result_item(response_json(response)).get("project")
    if not isinstance(project, dict):
        raise ResponseStructureError("响应缺少 result.item.project 对象")
    assert_not_empty(project.get("id"), "项目 id")
    return project


def get_role(response: requests.Response) -> dict[str, Any]:
    """从创建角色响应中读取角色对象。"""

    role = get_result_item(response_json(response))
    assert_not_empty(role.get("id"), "角色 id")
    return role


def get_role_list(response: requests.Response) -> list[dict[str, Any]]:
    """从角色列表响应中读取角色列表。"""

    items = get_result_items(response_json(response))
    for index, item in enumerate(items):
        if not isinstance(item, dict) or item.get("id") in (None, ""):
            raise ResponseStructureError(f"角色列表第 {index} 项缺少 id")
    return items


def get_first_model_eid(response: requests.Response, model_name: str) -> str:
    """从模型列表响应中读取第一条模型的 eid。"""

    items = get_result_items(response_json(response))
    assert_not_empty(items, f"{model_name} 模型列表")
    eid = items[0].get("eid")
    assert_not_empty(eid, f"{model_name} 模型 eid")
    return str(eid)
