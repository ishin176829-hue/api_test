# 这个文件提供常见签名工具。
# 很多公司接口会要求请求参数里带 timestamp、nonce、sign 等字段。

import hashlib
import hmac
import secrets
import time
from typing import Any


def timestamp_ms() -> str:
    """返回当前时间戳，单位是毫秒。"""

    # time.time() 返回秒，乘以 1000 后转成毫秒。
    return str(int(time.time() * 1000))


def nonce(length: int = 16) -> str:
    """生成随机字符串，用于接口防重放。"""

    # token_hex 会生成十六进制字符串。
    # length // 2 是因为 1 个字节会变成 2 个十六进制字符。
    return secrets.token_hex(length // 2)


def canonical_query(params: dict[str, Any]) -> str:
    """把参数按 key 排序后拼成 a=1&b=2 的字符串。"""

    # 用列表收集每个 key=value 片段。
    items = []

    # 签名通常要求参数名按字典序排序，保证每次生成的字符串一致。
    for key in sorted(params):
        value = params[key]

        # None 值不参与签名，避免出现 a=None 这种无意义内容。
        if value is None:
            continue
        items.append(f"{key}={value}")

    # 用 & 连接成标准查询字符串。
    return "&".join(items)


def hmac_sha256_sign(params: dict[str, Any], secret: str) -> str:
    """使用 HMAC-SHA256 算法生成签名。"""

    # 先把参数拼成稳定字符串。
    message = canonical_query(params)

    # secret 是密钥，message 是待签名内容，hexdigest 返回十六进制签名字符串。
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


def sha256_sign(params: dict[str, Any], secret: str) -> str:
    """使用普通 SHA256 算法生成签名。"""

    # 有些接口要求把 secret 拼到参数字符串末尾再做 SHA256。
    message = f"{canonical_query(params)}&secret={secret}"
    return hashlib.sha256(message.encode("utf-8")).hexdigest()
