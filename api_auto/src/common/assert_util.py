# 这个文件封装通用断言。
# 测试用例里优先调用这些断言函数，而不是到处手写 assert，这样失败信息更统一。

from typing import Any

import requests


def response_json(response: requests.Response) -> dict[str, Any]:
    """把接口响应解析成 JSON 字典。"""

    # 如果响应体不是 JSON，直接抛出更易懂的断言失败信息。
    try:
        data = response.json()
    except ValueError as exc:
        raise AssertionError(f"Response is not JSON: {response.text[:300]}") from exc

    # 当前框架约定接口响应应该是 JSON 对象，也就是 Python dict。
    if not isinstance(data, dict):
        raise AssertionError(f"Response JSON should be object, got {type(data).__name__}")
    return data


def assert_status_code(response: requests.Response, expected_status: int) -> None:
    """断言 HTTP 状态码是否符合预期。"""

    # 如果状态码不一致，把响应体也带出来，方便定位后端返回了什么。
    assert response.status_code == expected_status, (
        f"Expected status {expected_status}, got {response.status_code}. "
        f"Response body: {response.text[:500]}"
    )


def assert_business_code(response: requests.Response, expected_code: Any) -> dict[str, Any]:
    """断言业务返回码是否符合预期，并返回响应 JSON。"""

    data = response_json(response)
    actual_code = data.get("code")
    assert str(actual_code) == str(expected_code), (
        f"Expected business code {expected_code!r}, got {actual_code!r}. "
        f"Response body: {response.text[:500]}"
    )
    return data


def assert_json_value(response: requests.Response, path: str, expected_value: Any) -> None:
    """断言 JSON 中某个路径的值。

    例如 path="data.id" 表示检查 response.json()["data"]["id"]。
    """

    # 先解析 JSON，再按照 data.id 这种路径取值。
    data = response_json(response)
    actual = _get_by_path(data, path)

    # 实际值和预期值不一致时，输出具体路径，方便快速定位。
    assert actual == expected_value, f"Expected JSON path '{path}' to be {expected_value!r}, got {actual!r}"


def assert_json_contains(response: requests.Response, expected: dict[str, Any]) -> None:
    """断言响应 JSON 包含某些字段和值。"""

    data = response_json(response)
    _assert_subset(data, expected)


def assert_not_empty(value: Any, name: str = "value") -> None:
    """断言某个值不能为空。"""

    assert value not in (None, "", [], {}), f"{name} should not be empty"


def _get_by_path(data: Any, path: str) -> Any:
    """根据点号路径从字典中取值，支持简单数组下标。

    例子：
    data.id 表示 data["data"]["id"]
    data.items[0].id 表示 data["data"]["items"][0]["id"]
    """

    current = data
    for part in path.split("."):
        # 处理 items[0] 这种数组写法。
        if "[" in part and part.endswith("]"):
            key, index = part[:-1].split("[", 1)
            current = current[key][int(index)]
        else:
            # 普通字段直接按字典 key 获取。
            current = current[part]
    return current


def _assert_subset(actual: Any, expected: Any, prefix: str = "") -> None:
    """递归判断 expected 是否是 actual 的子集。"""

    # 如果 expected 是字典，就逐个 key 往下检查。
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{prefix or 'root'} should be dict"
        for key, expected_value in expected.items():
            assert key in actual, f"Missing key '{prefix + key}'"
            _assert_subset(actual[key], expected_value, f"{prefix}{key}.")
        return

    # 如果 expected 不是字典，就直接比较最终值。
    assert actual == expected, f"Expected {prefix[:-1]}={expected!r}, got {actual!r}"
