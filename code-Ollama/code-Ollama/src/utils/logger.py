import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Optional


def setup_logger(
    name: str = "food_safety_agent",
    log_dir: str = "logs",
    level: int = logging.INFO,
    console_output: bool = True,
    file_output: bool = True,
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 5
) -> logging.Logger:
    """
    配置并返回日志记录器

    Args:
        name: 日志记录器名称
        log_dir: 日志文件存放目录
        level: 日志级别
        console_output: 是否输出到控制台
        file_output: 是否输出到文件
        max_bytes: 单个日志文件最大字节数（默认 5MB）
        backup_count: 日志文件保留份数

    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if file_output:
        os.makedirs(log_dir, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = os.path.join(log_dir, f"agent_{today}.log")
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


class ChatLogger:
    """
    智能体对话记录器
    将用户与助手的对话持久化到日志文件，便于追溯与分析
    """

    def __init__(self, log_dir: str = "logs"):
        self.logger = setup_logger("chat", log_dir=log_dir)
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.logger.info(f"=== 新会话开始 SessionID={self.session_id} ===")

    def log_user_input(self, user_input: str):
        self.logger.info(f"[用户] {user_input}")

    def log_assistant_reply(self, reply: str):
        self.logger.info(f"[助手] {reply[:200]}...")

    def log_error(self, error_msg: str):
        self.logger.error(f"[错误] {error_msg}")

    def log_reset(self):
        self.logger.info("[系统] 对话历史已重置")

    def log_session_end(self):
        self.logger.info(f"=== 会话结束 SessionID={self.session_id} ===")


class PerformanceLogger:
    """
    性能监控日志
    记录 LLM API 调用耗时、Token 消耗等指标
    """

    def __init__(self, log_dir: str = "logs"):
        self.logger = logging.getLogger("performance")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        if not self.logger.handlers:
            os.makedirs(log_dir, exist_ok=True)
            perf_file = os.path.join(log_dir, "performance.log")
            handler = logging.FileHandler(perf_file, encoding="utf-8")
            formatter = logging.Formatter(
                "%(asctime)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def log_llm_call(self, model: str, input_tokens: int, output_tokens: int, elapsed_ms: int):
        self.logger.info(
            f"LLM_CALL | model={model} | input_tokens={input_tokens} | "
            f"output_tokens={output_tokens} | elapsed_ms={elapsed_ms}"
        )

    def log_function_call(self, func_name: str, elapsed_ms: int, success: bool):
        status = "OK" if success else "FAIL"
        self.logger.info(
            f"FUNC_CALL | func={func_name} | elapsed_ms={elapsed_ms} | status={status}"
        )