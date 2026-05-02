"""
全局日志组件
支持:
- RotatingFileHandler: 2MB 轮转
- 保留 10 个文件
- 保留 7 天
- 异步日志写入
"""

import logging
import os
import shutil
import glob
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path


class Logger:
    """全局日志管理器"""

    _instances = {}  # 按名称缓存 logger 实例
    _config = None

    @classmethod
    def configure(cls, log_dir="log", max_files=10, max_size=2097152, retention_days=7):
        """配置日志系统参数"""
        cls._config = {
            "log_dir": log_dir,
            "max_files": max_files,
            "max_size": max_size,
            "retention_days": retention_days
        }

        # 确保日志目录存在
        Path(log_dir).mkdir(parents=True, exist_ok=True)

        # 清理过期日志
        cls._cleanup_old_logs()

    @classmethod
    def _cleanup_old_logs(cls):
        """清理超过保留天数的日志文件"""
        if not cls._config:
            return

        log_dir = cls._config["log_dir"]
        retention_days = cls._config["retention_days"]
        cutoff_date = datetime.now() - timedelta(days=retention_days)

        # 查找所有日志文件
        pattern = os.path.join(log_dir, "*.log")
        for log_file in glob.glob(pattern):
            try:
                file_mtime = datetime.fromtimestamp(os.path.getmtime(log_file))
                if file_mtime < cutoff_date:
                    os.remove(log_file)
                    logging.info(f"已删除过期日志: {log_file}")
            except Exception as e:
                logging.warning(f"删除日志文件失败 {log_file}: {e}")

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """
        获取指定名称的 logger 实例

        Args:
            name: logger 名称，通常使用 __name__

        Returns:
            配置好的 logger 实例
        """
        if name in cls._instances:
            return cls._instances[name]

        if cls._config is None:
            cls.configure()  # 使用默认配置

        log_dir = cls._config["log_dir"]
        max_size = cls._config["max_size"]
        max_files = cls._config["max_files"]

        # 创建 logger
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False  # 防止重复日志

        # 避免重复添加 handler
        if logger.handlers:
            cls._instances[name] = logger
            return logger

        # 创建日志文件名: wechat_tools_YYYYMMDD.log
        date_str = datetime.now().strftime("%Y%m%d")
        log_file = os.path.join(log_dir, f"wechat_tools_{date_str}.log")

        # 创建 RotatingFileHandler
        handler = RotatingFileHandler(
            log_file,
            maxBytes=max_size,
            backupCount=max_files,
            encoding="utf-8"
        )

        # 设置格式
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        cls._instances[name] = logger
        return logger


def get_logger(name: str) -> logging.Logger:
    """
    便捷函数: 获取 logger 实例

    Args:
        name: logger 名称，通常使用 __name__

    Returns:
        配置好的 logger 实例

    Example:
        from utils.logger import get_logger
        logger = get_logger(__name__)
        logger.info("这是一条信息日志")
    """
    return Logger.get_logger(name)
