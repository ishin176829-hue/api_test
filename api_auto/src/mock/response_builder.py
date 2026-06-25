# mock 响应构造工具，与 response_mapper 使用同一响应信封。

from typing import Any


def gw_body(
    code: str | int,
    msg: str,
    *,
    item: dict[str, Any] | None = None,
    items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """构造剧梦网关统一响应体。"""

    result: dict[str, Any] = {}
    if item is not None:
        result["item"] = item
    if items is not None:
        result["items"] = items
    return {"code": str(code), "msg": msg, "result": result}


def gw_success(
    *,
    item: dict[str, Any] | None = None,
    items: list[dict[str, Any]] | None = None,
    msg: str = "success",
) -> dict[str, Any]:
    """构造成功响应体。"""

    return gw_body("0", msg, item=item, items=items)
