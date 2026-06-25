# 本地 mock 传输层，模拟剧梦网关与演示用户接口。

import json
from urllib.parse import urlparse

from requests import Response

from src.mock.handlers.project import ProjectHandler
from src.mock.handlers.user_demo import UserDemoHandler
from src.mock.response_builder import gw_body

MOCK_TOKEN = "mock-token"

PROJECT_PATHS = {
    "/gw/storyboard/endpoint/list": "model_list",
    "/gw/storyboard/project/createDramaProject": "create_drama_project",
    "/gw/storyboard/project/createFreeProject": "create_free_project",
    "/gw/storyboard/project/getProjectInfo": "get_project_info",
    "/gw/storyboard/project/deleteProject": "delete_project",
    "/gw/storyboard/api/createProjectLibraryWithImages": "create_project_library_with_images",
    "/gw/storyboard/api/projectLibraryList": "project_library_list",
}


class MockTransport:
    """本地 mock 后端，响应结构与真实剧梦网关保持一致。"""

    def __init__(self, username: str, password: str, token: str, auth_config: dict[str, str]) -> None:
        self.token = token
        self.auth_config = auth_config
        self.user_handler = UserDemoHandler(username, password, token)
        self.project_handler = ProjectHandler()

    def __call__(self, method: str, url: str, **kwargs) -> Response:
        """分发 mock 请求。"""

        path = urlparse(url).path
        headers = kwargs.get("headers") or {}
        body = kwargs.get("json") or {}

        if method == "POST" and path == "/api/login":
            return self.user_handler.login(url, body, self._json_response)

        if method == "POST" and path == "/api/logout":
            unauthorized = self._require_auth(url, headers)
            if unauthorized is not None:
                return unauthorized
            return self.user_handler.logout(url, self._json_response)

        if path == "/api/users/me":
            unauthorized = self._require_auth(url, headers)
            if unauthorized is not None:
                return unauthorized
            if method == "GET":
                return self.user_handler.get_current_user(url, self._json_response)
            if method == "PUT":
                return self.user_handler.update_current_user(url, body, self._json_response)

        if path in PROJECT_PATHS and method == "POST":
            unauthorized = self._require_auth(url, headers)
            if unauthorized is not None:
                return unauthorized
            handler_name = PROJECT_PATHS[path]
            handler = getattr(self.project_handler, handler_name)
            return handler(url, body, self._json_response)

        return self._json_response(url, 404, gw_body(404, "not found"))

    def _require_auth(self, url: str, headers: dict) -> Response | None:
        """检查请求头里的 token 是否正确。"""

        header_name = self.auth_config.get("token_header", "Authorization")
        token_prefix = self.auth_config.get("token_prefix", "Bearer")
        expected_token = f"{token_prefix} {self.token}".strip() if token_prefix else self.token
        actual_token = self._get_header(headers, header_name)
        if actual_token != expected_token:
            return self._json_response(url, 401, gw_body(401, "unauthorized"))
        return None

    def _get_header(self, headers: dict, header_name: str) -> str:
        """按不区分大小写的方式读取请求头。"""

        for key, value in headers.items():
            if key.lower() == header_name.lower():
                return value
        return ""

    def _json_response(self, url: str, status_code: int, body: dict) -> Response:
        """构造 mock Response 对象。"""

        response = Response()
        response.status_code = status_code
        response.url = url
        response.headers["Content-Type"] = "application/json"
        response._content = json.dumps(body).encode("utf-8")
        return response
