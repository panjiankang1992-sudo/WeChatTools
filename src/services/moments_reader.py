"""
朋友圈读取模块
自动读取微信朋友圈内容并保存

依赖:
    - uiautomator2
    - services.ocr (EasyOCR) - 延迟导入
    - services.wechat_api
"""

import os
import time
import uuid
import json
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Optional, Tuple, Dict, Any

import uiautomator2 as u2

from utils.logger import get_logger
from utils.config import Config
from services.wechat_api import WeChatAPI

logger = get_logger(__name__)


def _get_ocr():
    """延迟导入 OCR"""
    from services.ocr import ocr_image, find_text, find_all_text, OCRResult
    return ocr_image, find_text, find_all_text, OCRResult


class MediaInfo:
    """多媒体信息"""

    def __init__(self, media_type: str, path: str, size: int = 0, width: int = 0, height: int = 0):
        self.type = media_type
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
            media_type=data.get("type", "image"),
            path=data.get("path", ""),
            size=data.get("size", 0),
            width=data.get("width", 0),
            height=data.get("height", 0)
        )


class MomentPost:
    """单条朋友圈帖子"""

    def __init__(
        self,
        post_id: str,
        author: str = "",
        text: str = "",
        timestamp: str = "",
        media_list: List[MediaInfo] = None,
        location: str = ""
    ):
        self.post_id = post_id
        self.author = author
        self.text = text
        self.timestamp = timestamp
        self.media_list = media_list or []
        self.location = location

    def to_dict(self) -> dict:
        return {
            "post_id": self.post_id,
            "author": self.author,
            "text": self.text,
            "timestamp": self.timestamp,
            "media_list": [m.to_dict() for m in self.media_list],
            "location": self.location
        }


class MomentsReader:
    """朋友圈读取器"""

    # 屏幕区域比例
    CONTENT_AREA_TOP_RATIO = 0.10   # 内容区域开始 (跳过顶部)
    CONTENT_AREA_BOTTOM_RATIO = 0.85  # 内容区域结束 (跳过底部输入框)
    POST_MIN_Y_RATIO = 0.15  # 第一条朋友圈最小Y
    POST_MAX_Y_RATIO = 0.90  # 最后一条朋友圈最大Y

    # 时间识别关键词
    TIME_KEYWORDS = ['刚刚', '分钟前', '小时前', '昨天', '前天']
    TIME_PATTERNS = [
        (r'(\d+)分钟前', lambda m: f"{m.group(1)}分钟前"),
        (r'(\d+)小时前', lambda m: f"{m.group(1)}小时前"),
        (r'昨天', lambda m: '昨天'),
        (r'(\d+)月(\d+)日', lambda m: f"{m.group(1)}月{m.group(2)}日"),
    ]

    def __init__(self, wechat_api: WeChatAPI = None):
        """
        初始化读取器

        Args:
            wechat_api: 微信API实例
        """
        self.api = wechat_api or WeChatAPI()
        self.screen_w = 1440
        self.screen_h = 3200
        self.screenshot_dir = Path("data/screenshots")
        self.media_base_dir = Path("data/media")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def _update_screen_size(self):
        """更新屏幕尺寸"""
        if self.api.device:
            info = self.api.device.info
            self.screen_w = info.get('displayWidth', 1440)
            self.screen_h = info.get('displayHeight', 3200)

    def _get_screenshot_path(self, prefix: str = "sns") -> str:
        """获取截图保存路径"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(self.screenshot_dir / f"{prefix}_{timestamp}.png")

    def _get_media_save_dir(self, date: str) -> Path:
        """获取媒体保存目录"""
        media_dir = self.media_base_dir / date
        media_dir.mkdir(parents=True, exist_ok=True)
        return media_dir

    def _save_screenshot(self) -> Tuple[str, int, int]:
        """
        保存截图

        Returns:
            (截图路径, 宽度, 高度)
        """
        self._update_screen_size()
        path = self._get_screenshot_path()

        if self.api.screenshot(path):
            logger.info(f"截图保存: {path}")
            return path, self.screen_w, self.screen_h
        else:
            logger.error("截图失败")
            return "", 0, 0

    def _download_media(self, x: int, y: int, date: str, index: int, media_type: str = "image") -> Optional[MediaInfo]:
        """
        下载媒体文件

        Args:
            x, y: 媒体在屏幕上的位置
            date: 日期目录
            index: 媒体索引
            media_type: 媒体类型

        Returns:
            MediaInfo 或 None
        """
        try:
            # 计算缩略图对应的实际图片位置
            # 缩略图通常在屏幕中间区域
            media_dir = self._get_media_save_dir(date)
            ext = "jpg" if media_type == "image" else "mp4"
            filename = f"{media_type}_{index}_{datetime.now().strftime('%H%M%S')}.{ext}"
            save_path = media_dir / filename

            # 使用 uiautomator2 的长按来触发保存
            if self.api.device:
                # 先点击图片区域
                self.api.device.click(x, y)
                time.sleep(0.5)

                # TODO: 实际实现需要检测是图片还是视频
                # 简化处理：假设是图片，使用 screencap 保存

            logger.info(f"媒体保存: {save_path}")
            return MediaInfo(
                media_type=media_type,
                path=str(save_path),
                size=0,
                width=0,
                height=0
            )

        except Exception as e:
            logger.error(f"下载媒体失败: {e}")
            return None

    def _parse_timestamp(self, ocr_results: List[OCRResult]) -> Tuple[Optional[str], bool]:
        """
        解析时间戳

        Args:
            ocr_results: OCR 识别结果

        Returns:
            (时间字符串, 是否为自己发布)
        """
        # 时间通常在每条朋友圈的左上角或右上角
        # 自己发布的朋友圈会有"删除"等选项

        timestamp = None
        is_own_post = True  # 默认假设是自己发布的

        for result in ocr_results:
            text = result.text

            # 检查时间关键词
            for keyword in self.TIME_KEYWORDS:
                if keyword in text:
                    timestamp = text
                    break

            # 检查是否是别人发布的时间戳（包含日期）
            if any(char.isdigit() for char in text) and '月' in text and '日' in text:
                timestamp = text

        return timestamp, is_own_post

    def _parse_post_content(self, ocr_results: List[OCRResult]) -> Tuple[str, List[Tuple[int, int]]]:
        """
        解析帖子内容（文字和媒体位置）

        Args:
            ocr_results: OCR 识别结果

        Returns:
            (文字内容, 媒体位置列表)
        """
        text_parts = []
        media_positions = []

        # 文字区域通常在 Y 较小的位置
        # 媒体区域通常在 Y 较大的位置
        sorted_results = sorted(ocr_results, key=lambda r: r.center_y)

        for result in sorted_results:
            text = result.text.strip()

            # 过滤时间、用户名等
            skip_patterns = ['刚刚', '分钟前', '小时前', '昨天', '删除', '评论', '赞']
            if any(p in text for p in skip_patterns):
                continue

            # 数字单独出现可能是时间
            if text.isdigit() and len(text) <= 2:
                continue

            # 非文字内容（emoji、符号）直接跳过
            if not any(c.isalnum() for c in text):
                continue

            text_parts.append(text)

        return " ".join(text_parts), media_positions

    def _detect_own_posts(self, ocr_results: List[OCRResult]) -> bool:
        """
        检测是否是自己的朋友圈帖子

        通过检查是否有"删除"按钮来判断
        """
        for result in ocr_results:
            if '删除' in result.text:
                return True
        return False

    def read_current_page(self) -> List[MomentPost]:
        """
        读取当前页面可见的朋友圈帖子

        Returns:
            帖子列表
        """
        # 截图
        screenshot_path, screen_w, screen_h = self._save_screenshot()
        if not screenshot_path:
            return []

        # OCR 识别
        try:
            ocr_image_fn, _, _, _ = _get_ocr()
            ocr_results = ocr_image_fn(screenshot_path, min_confidence=0.4)
            logger.info(f"OCR 识别到 {len(ocr_results)} 个元素")
        except Exception as e:
            logger.warning(f"OCR 识别失败: {e}")
            return []

        if not ocr_results:
            return []

        # 解析内容
        posts = []

        # 提取所有文字
        all_text = " ".join([r.text for r in ocr_results])
        logger.debug(f"页面文字: {all_text[:200]}")

        # 检测是否有"我的朋友圈"标识
        has_my_posts = '我' in all_text or '自己的' in all_text

        # 简化处理：假设当前页面显示的都是自己的朋友圈
        # 实际实现需要更复杂的布局分析

        # 提取文字内容
        text_content, media_positions = self._parse_post_content(ocr_results)

        if text_content:
            post = MomentPost(
                post_id=str(uuid.uuid4()),
                text=text_content,
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
                media_list=[]
            )
            posts.append(post)

        return posts

    def scroll_and_read(self, max_posts: int = 10, max_scrolls: int = 20) -> List[MomentPost]:
        """
        滚动并读取朋友圈

        Args:
            max_posts: 最大读取帖子数
            max_scrolls: 最大滚动次数

        Returns:
            帖子列表
        """
        all_posts = []

        # 进入朋友圈
        if not self.api.enter_moments():
            logger.error("无法进入朋友圈")
            return all_posts

        time.sleep(2)

        for scroll_idx in range(max_scrolls):
            logger.info(f"第 {scroll_idx + 1} 次滚动")

            # 读取当前页面
            posts = self.read_current_page()

            for post in posts:
                if len(all_posts) >= max_posts:
                    break
                all_posts.append(post)

            if len(all_posts) >= max_posts:
                logger.info(f"已读取 {len(all_posts)} 条朋友圈，停止")
                break

            # 滚动到下一批
            self._scroll_down()

        logger.info(f"共读取 {len(all_posts)} 条朋友圈")
        return all_posts

    def _scroll_down(self):
        """向下滑动"""
        # 从屏幕中间偏下位置向上滑动（相当于向下滚动）
        center_x = self.screen_w // 2
        start_y = int(self.screen_h * 0.75)
        end_y = int(self.screen_h * 0.25)

        logger.debug(f"滚动: ({center_x}, {start_y}) -> ({center_x}, {end_y})")
        self.api.swipe(center_x, start_y, center_x, end_y, duration=0.5)
        time.sleep(1)

    def _scroll_up(self):
        """向上滑动"""
        center_x = self.screen_w // 2
        start_y = int(self.screen_h * 0.25)
        end_y = int(self.screen_h * 0.75)

        logger.debug(f"滚动: ({center_x}, {start_y}) -> ({center_x}, {end_y})")
        self.api.swipe(center_x, start_y, center_x, end_y, duration=0.5)
        time.sleep(1)

    def read_yesterday(self) -> List[MomentPost]:
        """
        读取昨天的朋友圈

        Returns:
            帖子列表
        """
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        logger.info(f"读取 {yesterday} 的朋友圈...")

        # 进入朋友圈并滚动到昨天
        if not self.api.enter_moments():
            logger.error("无法进入朋友圈")
            return []

        time.sleep(2)

        # 滚动查找昨天的内容
        # 简化：读取前几页
        posts = self.scroll_and_read(max_posts=20, max_scrolls=10)

        # 过滤昨天的内容
        yesterday_posts = []
        for post in posts:
            if yesterday in post.timestamp:
                yesterday_posts.append(post)

        logger.info(f"找到 {len(yesterday_posts)} 条 {yesterday} 的朋友圈")
        return yesterday_posts


def read_moments_to_json(date: str = None, output_dir: str = "data/moments") -> bool:
    """
    读取朋友圈并保存为 JSON

    Args:
        date: 日期，默认为昨天
        output_dir: 输出目录

    Returns:
        是否成功
    """
    from services.moments import MomentsService

    if date is None:
        date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    logger.info(f"开始读取 {date} 的朋友圈...")

    # 创建读取器
    reader = MomentsReader()

    # 读取
    posts = reader.read_yesterday() if date == (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d") else reader.scroll_and_read()

    if not posts:
        logger.warning(f"没有读取到 {date} 的朋友圈")
        return True  # 不是错误，只是没有内容

    # 转换为任务格式
    from services.moments import MomentTask

    tasks = []
    for post in posts:
        task = MomentTask(
            date=date,
            task_id=post.post_id,
            rich_text=post.text,
            media_list=[MediaInfo(
                media_type=m.type,
                path=m.path,
                size=m.size,
                width=m.width,
                height=m.height
            ) for m in post.media_list]
        )
        tasks.append(task)

    # 保存
    service = MomentsService(data_dir=output_dir)
    success = True
    for task in tasks:
        if not service.save_task(task):
            success = False

    logger.info(f"保存完成: {len(tasks)} 条任务")
    return success


if __name__ == "__main__":
    # 测试读取
    print("开始读取朋友圈...")

    reader = MomentsReader()
    posts = reader.scroll_and_read(max_posts=5, max_scrolls=3)

    print(f"\n读取到 {len(posts)} 条朋友圈:")
    for i, post in enumerate(posts, 1):
        print(f"\n{i}. {post.text[:50]}..." if len(post.text) > 50 else f"\n{i}. {post.text}")
        print(f"   时间: {post.timestamp}")
        print(f"   媒体: {len(post.media_list)} 个")
