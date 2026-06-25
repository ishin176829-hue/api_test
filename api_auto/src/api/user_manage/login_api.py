# 这个文件封装“登录相关”的业务接口。
# 测试用例不直接写请求路径和请求体，而是调用这里的方法。

from src.common.http_client import http


class LoginAPI:
    """登录接口业务类。"""

    def __init__(self, paths: dict[str, str]) -> None:
        # paths 来自 config.yaml 的 api_path，用于集中管理接口路径。
        self.paths = paths

    def login(self, username: str, password: str):
        """调用 mock 环境账号密码登录接口。"""

        # 组装登录接口请求体。
        payload = {"username": username, "password": password}

        # 通过统一客户端发送 POST 请求。
        return http.post(self.paths["login"], json=payload)

    def get_verify_code(self, mobile: str):
        """调用真实环境获取验证码接口，并拿到后续登录需要的 verifyToken。"""

        # 剧梦登录接口虽然验证码固定为 999999，但仍然要求先获取 verifyToken。
        payload = {"mobile": mobile}

        # 接口路径来自 config.yaml 的 api_path.get_verify_code。
        return http.post(self.paths["get_verify_code"], json=payload)

    def sms_login(
        self,
        mobile: str,
        verify_code: str,
        verify_token: str | None = None,
        is_login: bool = True,
    ):
        """调用真实环境手机号验证码登录接口。"""

        # 测试环境支持直接传手机号和固定验证码 999999 登录。
        payload = {
            "mobile": mobile,
            "verifyCode": verify_code,
            "isLogin": is_login,
        }

        # 如果某些环境仍然要求 verifyToken，也可以继续传入。
        if verify_token:
            payload["verifyToken"] = verify_token

        # 登录成功后，响应 result.item.refreshToken 会作为后续接口 token。
        return http.post(self.paths["sms_login"], json=payload)

    def logout(self, headers: dict[str, str]):
        """调用退出登录接口。"""

        # 通过统一客户端发送 POST 请求。
        return http.post(self.paths["logout"], headers=headers)
