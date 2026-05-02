"""
朋友圈服务
功能:
- 读取朋友圈数据
- 保存朋友圈到本地
- 加载历史朋友圈
- 重发朋友圈
"""

import json
import uuid
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any

from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


def validate_date(date_str: str) -> bool:
    """
    验证日期格式

    Args:
        date_str: 日期字符串，格式 YYYY-MM-DD

    Returns:
        是否有效
    """
    if not date_str:
        return False
    pattern = r"^\d{4}-\d{2}-\d{2}$"
    if not re.match(pattern, date_str):
        return False
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_uuid(uuid_str: str) -> bool:
    """
    验证 UUID 格式

    Args:
        uuid_str: UUID 字符串

    Returns:
        是否有效
    """
    if not uuid_str:
        return False
    pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    return bool(re.match(pattern, uuid_str.lower()))


class MediaInfo:
    """多媒体信息"""

    def __init__(self, type: str, path: str, size: int = 0, width: int = 0, height: int = 0):
        self.type = type
        self.path = path
        self.size = size
        self.width = width
        self.height = height

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "path": self.path,
            "size": self.size,
            "width": self.width,
            "height": self.height
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MediaInfo":
        return cls(
            type=data.get("type", "image"),
            path=data.get("path", ""),
            size=data.get("size", 0),
            width=data.get("width", 0),
            height=data.get("height", 0)
        )


class MomentTask:
    """朋友圈任务"""

    def __init__(
        self,
        date: str,
        task_id: str = None,
        rich_text: str = "",
        media_list: List[MediaInfo] = None,
        created_at: str = None
    ):
        self.date = date
        self.task_id = task_id or str(uuid.uuid4())
        self.rich_text = rich_text
        self.media_list = media_list or []
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "rich_text": self.rich_text,
            "media_list": [m.to_dict() for m in self.media_list],
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: dict, date: str) -> "MomentTask":
        media_list = [MediaInfo.from_dict(m) for m in data.get("media_list", [])]
        return cls(
            date=date,
            task_id=data.get("task_id", str(uuid.uuid4())),
            rich_text=data.get("rich_text", ""),
            media_list=media_list,
            created_at=data.get("created_at", datetime.now().isoformat())
        )


class MomentsService:
    """朋友圈服务"""

    def __init__(self, data_dir: str = None):
        self.data_dir = data_dir or Config.get("data_dir", "data/moments")
        self.media_dir = Config.get("media_dir", "data/media")
        Path(self.data_dir).mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, date: str) -> Path:
        """获取指定日期的文件路径"""
        return Path(self.data_dir) / f"{date}.json"

    def save_task(self, task: MomentTask) -> bool:
        """
        保存单个朋友圈任务

        Args:
            task: 朋友圈任务对象

        Returns:
            是否保存成功
        """
        try:
            file_path = self._get_file_path(task.date)

            # 读取现有数据或创建新数据
            if file_path.exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {"date": task.date, "tasks": []}

            # 追加新任务
            data["tasks"].append(task.to_dict())

            # 写回文件
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"已保存朋友圈任务: {task.task_id} 日期: {task.date}")
            return True

        except Exception as e:
            logger.error(f"保存朋友圈任务失败: {e}")
            return False

    def load_tasks(self, date: str) -> List[MomentTask]:
        """
        加载指定日期的朋友圈任务

        Args:
            date: 日期，格式 YYYY-MM-DD

        Returns:
            任务列表
        """
        try:
            file_path = self._get_file_path(date)

            if not file_path.exists():
                logger.debug(f"日期 {date} 没有朋友圈记录")
                return []

            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            tasks = [MomentTask.from_dict(t, date) for t in data.get("tasks", [])]
            logger.info(f"已加载 {len(tasks)} 个朋友圈任务: {date}")
            return tasks

        except Exception as e:
            logger.error(f"加载朋友圈任务失败: {e}")
            return []

    def find_available_task(self, start_date: str = None, max_fallback_days: int = 7) -> Optional[MomentTask]:
        """
        查找可用的朋友圈任务（带回溯）

        Args:
            start_date: 起始日期，默认为昨天
            max_fallback_days: 最大回溯天数

        Returns:
            第一个找到的任务，或 None
        """
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        current_date = datetime.strptime(start_date, "%Y-%m-%d")

        for i in range(max_fallback_days):
            date_str = current_date.strftime("%Y-%m-%d")
            tasks = self.load_tasks(date_str)

            if tasks:
                logger.info(f"找到 {len(tasks)} 个任务: {date_str}")
                return tasks[0]  # 返回第一个任务

            # 顺移一天
            current_date -= timedelta(days=1)

        logger.warning(f"在 {max_fallback_days} 天内未找到可用的朋友圈任务")
        return None

    def read_moments_from_source(self) -> List[MomentTask]:
        """
        从数据源读取朋友圈（模拟实现）
        实际项目中应接入真实的微信 API 或第三方工具

        Returns:
            朋友圈任务列表
        """
        # TODO: 接入真实数据源
        # 目前返回模拟数据用于测试
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        mock_tasks = [
            MomentTask(
                date=yesterday,
                rich_text="今天天气真好！",
                media_list=[
                    MediaInfo(type="image", path="data/media/sunny_day.jpg", size=102400, width=1920, height=1080)
                ]
            )
        ]

        logger.info(f"从数据源读取到 {len(mock_tasks)} 条朋友圈")
        return mock_tasks

    def read_and_save_yesterday(self) -> bool:
        """
        读取昨日朋友圈并保存

        Returns:
            是否成功
        """
        logger.info("开始读取昨日朋友圈...")

        tasks = self.read_moments_from_source()

        if not tasks:
            logger.warning("昨日没有朋友圈内容")
            return True  # 不是错误，只是没有内容

        success = True
        for task in tasks:
            if not self.save_task(task):
                success = False

        logger.info(f"昨日朋友圈保存完成: {len(tasks)} 条")
        return success

    def send_moment(self, task: MomentTask) -> bool:
        """
        发送朋友圈

        Args:
            task: 朋友圈任务

        Returns:
            是否发送成功
        """
        logger.info(f"开始发送朋友圈: {task.task_id}")
        logger.info(f"  文本内容: {task.rich_text[:50]}..." if len(task.rich_text) > 50 else f"  文本内容: {task.rich_text}")
        logger.info(f"  多媒体数量: {len(task.media_list)}")

        # 验证多媒体文件存在
        valid_media = []
        for media in task.media_list:
            media_path = Path(media.path)
            if not media_path.exists():
                logger.warning(f"多媒体文件不存在，跳过: {media.path}")
                continue
            valid_media.append(media)

        if len(valid_media) < len(task.media_list):
            logger.warning(f"部分多媒体文件不存在，已跳过无效文件")

        # 获取配置
        use_real_api = Config.get("use_real_wechat_api", False)
        wechat_device = Config.get("wechat_device", None)

        if use_real_api:
            # 使用真实微信 API
            try:
                from services.wechat_api import WeChatAPI

                api = WeChatAPI(wechat_device)

                # 准备图片路径
                image_paths = [media.path for media in valid_media]

                success = api.send_moment(task.rich_text, image_paths)
                if success:
                    logger.info(f"朋友圈发送成功: {task.task_id}")
                else:
                    logger.error(f"朋友圈发送失败: {task.task_id}")
                return success
            except ImportError:
                logger.warning("uiautomator2 未安装，使用模拟模式")
                logger.info(f"朋友圈发送成功(模拟): {task.task_id}")
                return True
            except Exception as e:
                logger.error(f"调用微信 API 失败: {e}")
                return False
        else:
            # 模拟发送
            logger.info(f"朋友圈发送成功(模拟): {task.task_id}")
            return True

    def list_available_dates(self) -> List[Dict[str, Any]]:
        """
        列出所有可用的日期及其任务数量

        Returns:
            日期信息列表
        """
        result = []
        data_path = Path(self.data_dir)

        if not data_path.exists():
            return result

        for json_file in sorted(data_path.glob("*.json"), reverse=True):
            try:
                date_str = json_file.stem
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    task_count = len(data.get("tasks", []))
                    result.append({
                        "date": date_str,
                        "task_count": task_count
                    })
            except Exception as e:
                logger.warning(f"读取 {json_file} 失败: {e}")

        return result
