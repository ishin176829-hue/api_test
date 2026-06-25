# 这个文件封装“用户相关”的业务接口。
# 例如获取当前用户信息、修改当前用户资料。

from src.common.http_client import http


class UserAPI:
    """用户接口业务类。"""

    def __init__(self, paths: dict[str, str]) -> None:
        # paths 来自 config.yaml 的 api_path。
        self.paths = paths

    def get_current_user(self, headers: dict[str, str]):
        """获取当前登录用户信息。"""

        # GET /api/users/me，一般需要带登录 token。
        return http.get(self.paths["current_user"], headers=headers)

    def update_current_user(self, headers: dict[str, str], payload: dict):
        """修改当前登录用户资料。"""

        # PUT /api/users/me，请求体 payload 里放要修改的字段。
        return http.put(self.paths["current_user"], headers=headers, json=payload)
