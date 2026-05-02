"""
调度器服务
功能:
- 定时任务调度
- 自动清理过期数据
"""

import time
import threading
from datetime import datetime, timedelta
from typing import Callable, Optional
from pathlib import Path
import glob

from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


class Scheduler:
    """任务调度器"""

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def schedule_daily(self, hour: int, minute: int, callback: Callable) -> None:
        """
        调度每日执行的任务

        Args:
            hour: 小时 (0-23)
            minute: 分钟 (0-59)
            callback: 回调函数
        """
        logger.info(f"调度每日任务: {hour:02d}:{minute:02d}")

        def run():
            self._running = True
            while self._running:
                now = datetime.now()
                target_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)

                # 如果已过目标时间，设为明天
                if now >= target_time:
                    target_time += timedelta(days=1)

                seconds_until = (target_time - now).total_seconds()
                logger.info(f"下次执行时间: {target_time}, 等待 {seconds_until:.0f} 秒")

                # 使用分阶段等待，避免立即退出
                while seconds_until > 0 and self._running:
                    time.sleep(min(60, seconds_until))  # 最多等待60秒
                    seconds_until = (target_time - datetime.now()).total_seconds()

                if self._running:
                    try:
                        logger.info("执行定时任务...")
                        callback()
                        logger.info("定时任务执行完成")
                    except Exception as e:
                        logger.error(f"定时任务执行失败: {e}")

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """停止调度器"""
        logger.info("停止调度器")
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)


def cleanup_old_data(data_dir: str = None, retention_days: int = 7) -> int:
    """
    清理过期数据

    Args:
        data_dir: 数据目录路径
        retention_days: 保留天数

    Returns:
        删除的文件数量
    """
    if data_dir is None:
        data_dir = Config.get("data_dir", "data/moments")

    logger.info(f"开始清理过期数据，保留 {retention_days} 天")

    data_path = Path(data_dir)
    if not data_path.exists():
        logger.info("数据目录不存在，无需清理")
        return 0

    cutoff_date = datetime.now() - timedelta(days=retention_days)
    deleted_count = 0

    for json_file in glob.glob(str(data_path / "*.json")):
        try:
            file_date_str = Path(json_file).stem  # 获取文件名作为日期
            file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

            if file_date < cutoff_date:
                Path(json_file).unlink()
                deleted_count += 1
                logger.info(f"已删除过期文件: {json_file}")
        except ValueError:
            # 不是日期格式的文件，跳过
            logger.debug(f"跳过非日期格式文件: {json_file}")
        except Exception as e:
            logger.warning(f"删除文件失败 {json_file}: {e}")

    logger.info(f"清理完成，删除了 {deleted_count} 个文件")
    return deleted_count


def cleanup_old_logs(log_dir: str = None, retention_days: int = 7) -> int:
    """
    清理过期日志

    Args:
        log_dir: 日志目录路径
        retention_days: 保留天数

    Returns:
        删除的文件数量
    """
    if log_dir is None:
        log_dir = Config.get("log_dir", "log")

    logger.info(f"开始清理过期日志，保留 {retention_days} 天")

    log_path = Path(log_dir)
    if not log_path.exists():
        logger.info("日志目录不存在，无需清理")
        return 0

    cutoff_date = datetime.now() - timedelta(days=retention_days)
    deleted_count = 0

    for log_file in glob.glob(str(log_path / "*.log")):
        try:
            file_mtime = datetime.fromtimestamp(Path(log_file).stat().st_mtime)

            if file_mtime < cutoff_date:
                Path(log_file).unlink()
                deleted_count += 1
                logger.info(f"已删除过期日志: {log_file}")
        except Exception as e:
            logger.warning(f"删除日志失败 {log_file}: {e}")

    logger.info(f"日志清理完成，删除了 {deleted_count} 个文件")
    return deleted_count


def cleanup_all(retention_days: int = 7) -> dict:
    """
    清理所有过期数据

    Args:
        retention_days: 保留天数

    Returns:
        清理统计信息
    """
    logger.info("开始全量数据清理...")

    stats = {
        "data_files": cleanup_old_data(retention_days=retention_days),
        "log_files": cleanup_old_logs(retention_days=retention_days)
    }

    logger.info(f"全量清理完成: {stats}")
    return stats
