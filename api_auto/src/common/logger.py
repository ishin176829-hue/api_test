# 这个文件负责创建日志对象。
# 运行测试时，请求日志和响应日志都会写到 logs/ 下的按天日志文件，同时也会输出到控制台。

import logging
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler

from src.common.yaml_util import PROJECT_ROOT

LOG_DATE_FORMAT = "%Y%m%d"
LOG_BACKUP_DAYS = 30
DEFAULT_LOG_FILE_NAME = "api_auto_{date}.log"


def setup_logger(
    name: str = "api_auto",
    level: str | int = "INFO",
    file_name: str = DEFAULT_LOG_FILE_NAME,
) -> logging.Logger:
    """创建并返回框架统一 logger。"""

    # logging.getLogger(name) 会按名称获取同一个 logger。
    logger = logging.getLogger(name)

    # 如果 logger 已经加过 handler，就直接返回，避免重复打印同一条日志。
    if logger.handlers:
        return logger

    # 支持传入 "INFO" 这种字符串，也支持直接传 logging.INFO 这种整数。
    log_level = logging.getLevelName(level.upper()) if isinstance(level, str) else level
    logger.setLevel(log_level)

    # 禁止日志继续往 root logger 传播，避免控制台重复输出。
    logger.propagate = False

    # 日志目录不存在时自动创建。
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    resolved_file_name = _resolve_log_file_name(file_name)

    # 定义日志格式：时间 | 等级 | logger 名称 | 日志内容。
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台日志 handler：运行时可以直接在终端看到。
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(log_level)

    # 文件日志 handler：每天生成独立日志文件，便于定位某天运行记录。
    file_handler = TimedRotatingFileHandler(
        log_dir / resolved_file_name,
        when="midnight",
        interval=1,
        backupCount=LOG_BACKUP_DAYS,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)

    # 一个 logger 可以同时绑定多个 handler，所以这里同时写控制台和文件。
    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
    return logger


def _resolve_log_file_name(file_name: str) -> str:
    """解析日志文件名中的日期占位符。"""

    today = datetime.now().strftime(LOG_DATE_FORMAT)
    if "{date}" in file_name:
        return file_name.format(date=today)
    return file_name
