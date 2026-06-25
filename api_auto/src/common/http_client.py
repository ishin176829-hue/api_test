# 这个文件封装统一 HTTP 请求能力。
# 所有业务接口都通过 HttpClient 发请求，这样日志、超时、SSL、脱敏等能力可以集中维护。

import json
import time
from collections.abc import Callable
from typing import Any

import requests

try:
    import allure
except ImportError:  # pragma: no cover - 允许未安装 allure 时运行基础能力
    allure = None


# 日志里遇到这些字段名时，会自动把值替换成 ***，防止账号、验证码或 token 泄露。
SENSITIVE_KEYS = {
    "authorization",
    "token",
    "password",
    "secret",
    "api_key",
    "apikey",
    "mobile",
    "verifycode",
    "verifytoken",
    "refreshtoken",
}

# 日志中响应体最大保留字符数，避免模型列表这类大响应把日志刷得过长。
MAX_LOG_BODY_CHARS = 2000
DEFAULT_TIMEOUT = 10


def _mask_sensitive(value: Any) -> Any:
    """递归脱敏字典或列表中的敏感字段。"""

    # 如果是字典，就逐个字段检查 key 是否敏感。
    if isinstance(value, dict):
        masked = {}
        for key, item in value.items():
            if str(key).lower() in SENSITIVE_KEYS:
                masked[key] = "***"
            else:
                masked[key] = _mask_sensitive(item)
        return masked

    # 如果是列表，就对列表中每个元素继续脱敏。
    if isinstance(value, list):
        return [_mask_sensitive(item) for item in value]

    # 普通字符串、数字、None 等不需要处理，原样返回。
    return value


class HttpClient:
    """统一请求客户端。

    业务接口层只需要调用 get/post/put/delete 等方法，不需要关心日志和 URL 拼接细节。
    """

    def __init__(
        self,
        base_url: str = "",
        timeout: int | float = DEFAULT_TIMEOUT,
        verify_ssl: bool = True,
        default_headers: dict[str, str] | None = None,
        logger: Any | None = None,
        transport: Callable[..., requests.Response] | None = None,
    ) -> None:
        self.configure(
            base_url=base_url,
            timeout=timeout,
            verify_ssl=verify_ssl,
            default_headers=default_headers,
            logger=logger,
            transport=transport,
        )

    def configure(
        self,
        base_url: str,
        timeout: int | float = DEFAULT_TIMEOUT,
        verify_ssl: bool = True,
        default_headers: dict[str, str] | None = None,
        logger: Any | None = None,
        transport: Callable[..., requests.Response] | None = None,
    ) -> None:
        """按当前运行环境配置全局 HTTP 客户端。"""

        # base_url 是环境域名，例如 https://test-api.example.com。
        # rstrip("/") 是为了避免后面拼路径时出现两个斜杠。
        self.base_url = base_url.rstrip("/")

        # 默认超时时间和 SSL 证书校验开关来自 config.yaml。
        self.timeout = timeout
        self.verify_ssl = verify_ssl

        # requests.Session 可以复用连接，也可以统一保存默认请求头。
        self.session = requests.Session()
        self.session.headers.update(default_headers or {})

        # logger 用于输出请求和响应日志。
        self.logger = logger

        # transport 是可选的请求替身。
        # mock 环境会传入 MockTransport，这样不需要真实后端也能跑测试。
        self.transport = transport

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        """发送一次 HTTP 请求，并返回 requests.Response。"""

        # 先把相对路径拼成完整 URL。
        url = self._build_url(path)

        # 从 kwargs 中取出 headers，避免后面重复传参。
        headers = kwargs.pop("headers", None)

        # 组装 requests 需要的参数。
        # 如果调用方没有传 timeout/verify，就使用客户端默认值。
        request_kwargs = {
            "headers": headers,
            "timeout": kwargs.pop("timeout", self.timeout),
            "verify": kwargs.pop("verify", self.verify_ssl),
            **kwargs,
        }

        # 去掉值为 None 的参数，避免 requests 收到无意义参数。
        request_kwargs = {key: value for key, value in request_kwargs.items() if value is not None}

        # 请求前记录日志，方便失败时排查请求参数。
        self._log_request(method, url, request_kwargs)
        self._attach_allure_request(method, url, request_kwargs)

        # 记录开始时间，用于计算接口耗时。
        started = time.perf_counter()

        # 如果有 transport，就走 mock；否则走真实 requests 请求。
        if self.transport:
            response = self.transport(method=method.upper(), url=url, **request_kwargs)
        else:
            response = self.session.request(method=method.upper(), url=url, **request_kwargs)

        # 计算耗时并记录响应日志。
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        self._log_response(response, elapsed_ms)
        self._attach_allure_response(response, elapsed_ms)
        return response

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        """发送 GET 请求，常用于查询数据。"""

        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> requests.Response:
        """发送 POST 请求，常用于创建数据或登录。"""

        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> requests.Response:
        """发送 PUT 请求，常用于整体更新数据。"""

        return self.request("PUT", path, **kwargs)

    def patch(self, path: str, **kwargs: Any) -> requests.Response:
        """发送 PATCH 请求，常用于局部更新数据。"""

        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> requests.Response:
        """发送 DELETE 请求，常用于删除数据。"""

        return self.request("DELETE", path, **kwargs)

    def _build_url(self, path: str) -> str:
        """把接口路径拼成完整 URL。"""

        # 如果 path 已经是完整地址，就直接使用。
        if path.startswith(("http://", "https://", "mock://")):
            return path

        # 如果 path 没有 / 开头，就补一个 /，保证拼出来的 URL 正确。
        suffix = path if path.startswith("/") else f"/{path}"
        return f"{self.base_url}{suffix}"

    def _log_request(self, method: str, url: str, kwargs: dict[str, Any]) -> None:
        """打印请求日志。"""

        # 如果没有传 logger，就不打印日志。
        if not self.logger:
            return

        # 只取排查最常用的请求信息，避免日志太乱。
        payload = {
            "params": kwargs.get("params"),
            "json": kwargs.get("json"),
            "data": kwargs.get("data"),
            "headers": kwargs.get("headers"),
        }

        # 日志输出前先脱敏。
        self.logger.info(
            "HTTP request %s %s %s",
            method.upper(),
            url,
            json.dumps(_mask_sensitive(payload), ensure_ascii=False),
        )

    def _log_response(self, response: requests.Response, elapsed_ms: float) -> None:
        """打印响应日志。"""

        # 如果没有传 logger，就不打印日志。
        if not self.logger:
            return

        # 优先按 JSON 解析响应；如果不是 JSON，就截取前 1000 个字符。
        body: Any
        try:
            body = response.json()
        except ValueError:
            body = response.text[:1000]

        # 响应日志包含状态码、耗时和响应体，同样会脱敏。
        body_text = json.dumps(_mask_sensitive(body), ensure_ascii=False)
        if len(body_text) > MAX_LOG_BODY_CHARS:
            body_text = f"{body_text[:MAX_LOG_BODY_CHARS]}...<truncated>"

        self.logger.info(
            "HTTP response %s %sms %s",
            response.status_code,
            elapsed_ms,
            body_text,
        )

    def _attach_allure_request(self, method: str, url: str, kwargs: dict[str, Any]) -> None:
        """把请求信息挂载到 Allure 报告。"""

        if not allure:
            return

        payload = {
            "method": method.upper(),
            "url": url,
            "params": kwargs.get("params"),
            "json": kwargs.get("json"),
            "data": kwargs.get("data"),
            "headers": kwargs.get("headers"),
        }
        allure.attach(
            json.dumps(_mask_sensitive(payload), ensure_ascii=False, indent=2),
            name=f"HTTP 请求 {method.upper()}",
            attachment_type=allure.attachment_type.JSON,
        )

    def _attach_allure_response(self, response: requests.Response, elapsed_ms: float) -> None:
        """把响应信息挂载到 Allure 报告。"""

        if not allure:
            return

        try:
            body: Any = response.json()
        except ValueError:
            body = response.text[:MAX_LOG_BODY_CHARS]

        payload = {
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "url": response.url,
            "headers": dict(response.headers),
            "body": _mask_sensitive(body),
        }
        allure.attach(
            json.dumps(payload, ensure_ascii=False, indent=2),
            name=f"HTTP 响应 {response.status_code}",
            attachment_type=allure.attachment_type.JSON,
        )


# 全局 HTTP 单例。所有业务接口必须通过这个对象发送请求。
http = HttpClient()
