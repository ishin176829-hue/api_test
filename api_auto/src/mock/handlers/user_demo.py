# mock 环境演示用户接口处理器（/api/login、/api/users/me）。

from requests import Response

from src.mock.response_builder import gw_body, gw_success

MOCK_USER_ID = 10001
MAX_USERNAME_LENGTH = 32
MAX_NICKNAME_LENGTH = 20
PHONE_LENGTH = 11


class UserDemoHandler:
    """处理 mock 演示用户接口。"""

    def __init__(self, username: str, password: str, token: str) -> None:
        self.username = username
        self.password = password
        self.token = token
        self.user = {
            "id": MOCK_USER_ID,
            "username": username,
            "nickname": "Demo User",
            "phone": "18800000000",
        }

    def login(self, url: str, body: dict, json_response) -> Response:
        """模拟账号密码登录。"""

        username = body.get("username")
        password = body.get("password")

        if not username or not password:
            return json_response(
                url,
                400,
                gw_body(1001, "username and password are required"),
            )

        if not isinstance(username, str) or len(username) > MAX_USERNAME_LENGTH:
            return json_response(url, 400, gw_body(1003, "invalid username format"))

        if not username.replace("_", "").isalnum():
            return json_response(url, 400, gw_body(1004, "username contains illegal characters"))

        if username != self.username or password != self.password:
            return json_response(url, 401, gw_body(1002, "invalid username or password"))

        return json_response(
            url,
            200,
            gw_success(
                item={
                    "refreshToken": self.token,
                    "userId": self.user["id"],
                }
            ),
        )

    def get_current_user(self, url: str, json_response) -> Response:
        """模拟查询当前用户。"""

        return json_response(url, 200, gw_success(item=self.user.copy()))

    def update_current_user(self, url: str, body: dict, json_response) -> Response:
        """模拟修改当前用户资料。"""

        invalid_response = self._validate_user_payload(url, body, json_response)
        if invalid_response is not None:
            return invalid_response

        self.user.update({key: value for key, value in body.items() if value is not None})
        return json_response(url, 200, gw_success(item=self.user.copy()))

    def logout(self, url: str, json_response) -> Response:
        """模拟退出登录。"""

        return json_response(url, 200, gw_success(item={}))

    def _validate_user_payload(self, url: str, body: dict, json_response) -> Response | None:
        """校验用户资料修改参数。"""

        nickname = body.get("nickname")
        phone = body.get("phone")

        if nickname == "":
            return json_response(url, 400, gw_body(1003, "nickname is required"))

        if isinstance(nickname, str) and len(nickname) > MAX_NICKNAME_LENGTH:
            return json_response(url, 400, gw_body(1005, "nickname is too long"))

        if phone is not None and (not str(phone).isdigit() or len(str(phone)) != PHONE_LENGTH):
            return json_response(url, 400, gw_body(1004, "invalid phone"))

        return None
