"""
朋友圈读取模块

读取历史朋友圈内容并保存为任务列表

依赖:
    - uiautomator2
    - services.ocr (RapidOCR) - 延迟导入
"""

import json
import time
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from models.moment import MomentTask, MediaInfo, PageState, CalibrationData, MediaType
from utils.adb import ADB
from services.page_detector import PageDetector
from services.page_navigator import PageNavigator
from services.ocr import ocr_image

logger = logging.getLogger(__name__)


class MomentsReader:
    """朋友圈读取器"""

    # 多媒体保存目录（手机端）
    MEDIA_REMOTE_DIR = '/sdcard/WeChatTask'

    # 每页加载等待时间
    LOAD_WAIT = 2.0

    # 详情页加载等待时间
    DETAIL_WAIT = 1.5

    def __init__(self, adb: ADB, calibration: CalibrationData):
        """
        初始化读取器

        Args:
            adb: ADB 实例
            calibration: 校准数据
        """
        self.adb = adb
        self.calibration = calibration
        self.detector = PageDetector(adb)
        self.navigator = PageNavigator(adb, calibration, self.detector)

    def read_by_date(self, date_str: str) -> List[MomentTask]:
        """
        按日期读取朋友圈

        Args:
            date_str: 日期字符串 YYYY-MM-DD

        Returns:
            任务列表
        """
        logger.info(f"开始读取 {date_str} 的朋友圈")

        # 导航到"我的朋友圈"页面
        if not self._navigate_to_my_moments():
            logger.error("无法导航到我的朋友圈页面")
            return []

        # 滑动到目标日期
        if not self._scroll_to_date(date_str):
            logger.warning(f"未找到 {date_str} 的朋友圈内容")
            return []

        # 采集该日期的所有朋友圈
        tasks = self._collect_moments(date_str)

        logger.info(f"读取完成，共 {len(tasks)} 条朋友圈")
        return tasks

    def _navigate_to_my_moments(self) -> bool:
        """
        导航到"我的朋友圈"页面

        Flow: 首页 → 我 → 朋友圈入口 → 相册 → 我的朋友圈

        Returns:
            是否成功
        """
        logger.info("导航到我的朋友圈...")

        # 确保在主页
        if not self.navigator.go_to_main_home():
            return False

        # 点击"我"
        if not self.navigator.go_to_me():
            return False

        time.sleep(1)

        # 验证是否在"我"页面
        state = self.detector.capture_and_detect()
        if state != PageState.ME:
            logger.warning(f"当前页面状态: {state}，不在我页面")
            if not self.navigator.go_to_me():
                return False

        # 点击"朋友圈"入口
        sns_coords = self.calibration.sns_entry
        self.navigator.tap_absolute(*sns_coords)
        time.sleep(1.5)

        # 应该进入相册页面
        state = self.detector.capture_and_detect()
        logger.info(f"进入相册页面: {state}")

        # 点击右上角"我的朋友圈"
        my_sns_x = int(self.calibration.screen_width * 0.85)
        my_sns_y = int(self.calibration.screen_height * 0.05)
        self.navigator.tap_absolute(my_sns_x, my_sns_y)
        time.sleep(1.5)

        # 验证是否到达"我的朋友圈"页面
        state = self.detector.capture_and_detect()
        if state == PageState.MY_MOMENTS:
            logger.info("成功到达我的朋友圈页面")
            return True

        logger.warning(f"未能到达我的朋友圈页面，当前状态: {state}")
        return False

    def _scroll_to_date(self, target_date: str) -> bool:
        """
        滑动到目标日期

        Args:
            target_date: 目标日期 YYYY-MM-DD

        Returns:
            是否找到目标日期
        """
        logger.info(f"滑动查找日期: {target_date}")

        # 解析目标日期
        target_date_obj = datetime.strptime(target_date, "%Y-%m-%d")

        # 获取日期显示字符串
        date_display = self._format_date_for_display(target_date_obj)

        # 尝试最多滑动 20 次
        for i in range(20):
            # 截图并查找日期
            screenshot_path = f'/tmp/moments_scroll_{i}.png'
            self.adb.screenshot(screenshot_path)

            # OCR 识别日期标签
            results = ocr_image(screenshot_path)
            texts = [r.text for r in results]

            logger.debug(f"当前 OCR 识别: {texts[:5]}...")

            # 检查是否包含目标日期
            if date_display in texts:
                logger.info(f"找到目标日期: {date_display}")
                return True

            # 检查是否已经滑过头（比目标日期更早）
            past_keywords = ['更早']
            if any(kw in texts for kw in past_keywords):
                logger.info("已滑到尽头")
                return False

            # 上滑加载更多
            self.navigator.scroll_up(0.6)
            time.sleep(self.LOAD_WAIT)

        logger.warning(f"滑动 {20} 次仍未找到日期 {target_date}")
        return False

    def _format_date_for_display(self, date_obj: datetime) -> str:
        """
        格式化日期用于显示识别

        Args:
            date_obj: datetime 对象

        Returns:
            显示字符串
        """
        today = datetime.now().date()
        target = date_obj.date()

        if target == today:
            return '今天'
        elif target == today - timedelta(days=1):
            return '昨天'
        elif target == today - timedelta(days=2):
            return '前天'
        else:
            # 格式化为 M月D日
            return f"{target.month}月{target.day}日"

    def _collect_moments(self, date_str: str) -> List[MomentTask]:
        """
        采集朋友圈内容

        Args:
            date_str: 日期字符串

        Returns:
            任务列表
        """
        tasks = []
        sequence = 1

        # 用于去重
        seen_content = set()

        for i in range(50):  # 最多 50 条
            # 检测当前页面状态
            state = self.detector.capture_and_detect()
            if state != PageState.MY_MOMENTS:
                logger.info(f"页面状态变化: {state}，停止采集")
                break

            # 点击右侧内容列表中的下一条
            # 内容区域大约在屏幕右侧 60%-95%
            content_x = int(self.calibration.screen_width * 0.75)
            # 计算 Y 位置（假设每个内容块高度约屏幕的 15%）
            content_y_ratio = 0.15 + (i % 6) * 0.12
            content_y = int(self.calibration.screen_height * content_y_ratio)

            self.navigator.tap_absolute(content_x, content_y)
            time.sleep(self.DETAIL_WAIT)

            # 应该进入详情页
            state = self.detector.capture_and_detect()
            if state != PageState.DETAIL:
                # 可能是日期分隔符被点击了，继续下一条
                self.navigator.press_back()
                time.sleep(0.5)
                continue

            # 提取详情页内容
            task = self._extract_detail_content(sequence, date_str)
            if task:
                # 去重检查
                content_key = f"{task.rich_text[:50]}{len(task.media_list)}"
                if content_key not in seen_content:
                    seen_content.add(content_key)
                    tasks.append(task)
                    sequence += 1

            # 返回列表
            self.navigator.press_back()
            time.sleep(1)

        return tasks

    def _extract_detail_content(self, sequence: int, date_str: str) -> Optional[MomentTask]:
        """
        提取详情页内容

        Args:
            sequence: 序号
            date_str: 日期字符串

        Returns:
            任务对象或 None
        """
        # 截图
        screenshot_path = '/tmp/moment_detail.png'
        if not self.adb.screenshot(screenshot_path):
            logger.error("截图失败")
            return None

        # OCR 识别内容
        results = ocr_image(screenshot_path)
        texts = [r.text for r in results]

        # 提取富文本（排除日期、时间等）
        rich_text = self._extract_rich_text(texts)

        # 提取发布时间（左下角）
        publish_time = self._extract_publish_time(results, date_str)

        # 提取多媒体
        media_list = self._extract_media(results)

        return MomentTask(
            sequence=sequence,
            publish_time=publish_time,
            rich_text=rich_text,
            media_list=media_list
        )

    def _extract_rich_text(self, texts: List[str]) -> str:
        """
        提取富文本内容

        Args:
            texts: 识别到的文字列表

        Returns:
            富文本字符串
        """
        # 过滤掉时间、日期等干扰项
        noise = ['今天', '昨天', '前天', '分钟前', '小时前', '刚刚']
        rich_parts = []

        for text in texts:
            # 跳过太短的（可能是误识别）
            if len(text) < 2:
                continue
            # 跳过包含时间格式的
            if any(n in text for n in noise):
                continue
            rich_parts.append(text)

        return '\n'.join(rich_parts)

    def _extract_publish_time(self, results, date_str: str) -> str:
        """
        提取发布时间

        Args:
            results: OCR 结果
            date_str: 日期字符串

        Returns:
            发布时间字符串 YYYY-MM-DD HH:mm:ss
        """
        # 查找左下角的时间（通常在屏幕下方）
        # 假设时间格式为 HH:mm
        for r in results:
            text = r.text.strip()
            # 简单的时间格式匹配
            if len(text) >= 4 and ':' in text[-5:]:
                try:
                    time_part = text[-5:]
                    parts = time_part.split(':')
                    if len(parts) == 2 and all(p.isdigit() for p in parts):
                        hour = int(parts[0])
                        minute = int(parts[1])
                        if 0 <= hour <= 23 and 0 <= minute <= 59:
                            return f"{date_str} {time_part}:00"
                except:
                    pass

        # 默认返回日期开头
        return f"{date_str} 00:00:00"

    def _extract_media(self, results) -> List[MediaInfo]:
        """
        提取多媒体信息

        由于无法直接从 OCR 获取，需要通过长按保存的方式

        Args:
            results: OCR 结果

        Returns:
            多媒体列表（占位，后续通过长按获取）
        """
        # 查找"查看原图"或"保存图片"等关键词的位置
        # 如果没有找到，返回空列表
        # 实际实现中需要通过长按触发保存菜单
        return []

    def save_tasks(self, tasks: List[MomentTask], output_dir: str = 'data/moments') -> bool:
        """
        保存任务到 JSON 文件

        Args:
            tasks: 任务列表
            output_dir: 输出目录

        Returns:
            是否成功
        """
        if not tasks:
            logger.warning("没有任务需要保存")
            return False

        # 获取日期
        date_str = tasks[0].publish_time.split(' ')[0]

        # 创建输出目录
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 构建输出数据
        data = {
            'date': date_str,
            'tasks': [t.to_dict() for t in tasks]
        }

        # 保存文件
        file_path = output_path / f"{date_str}.json"
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"任务已保存: {file_path}")
            return True
        except Exception as e:
            logger.error(f"保存任务失败: {e}")
            return False


def read_yesterday() -> List[MomentTask]:
    """
    便捷函数：读取昨天的朋友圈

    Returns:
        任务列表
    """
    from services.device_calibration import calibrate_device
    from utils.adb import get_default_device

    adb = get_default_device()
    if adb is None:
        logger.error("无法获取 ADB 设备")
        return []

    calibration = calibrate_device()

    reader = MomentsReader(adb, calibration)
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    tasks = reader.read_by_date(yesterday)

    if tasks:
        reader.save_tasks(tasks)

    return tasks


if __name__ == "__main__":
    # 测试读取
    print("开始读取朋友圈...")
    tasks = read_yesterday()
    print(f"\n读取到 {len(tasks)} 条朋友圈:")
    for i, task in enumerate(tasks, 1):
        print(f"\n{i}. 时间: {task.publish_time}")
        print(f"   内容: {task.rich_text[:50]}..." if len(task.rich_text) > 50 else f"\n{i}. 内容: {task.rich_text}")