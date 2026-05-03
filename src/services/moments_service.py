"""
朋友圈服务 - 集成智能节点缓存的读取和发布

功能:
1. 读取朋友圈任务 - 使用缓存的节点位置快速导航
2. 发布朋友圈任务 - 使用缓存的节点位置快速导航
"""

import os
import sys
import time
import json
import tempfile
from typing import List, Optional, Tuple
from datetime import datetime, timedelta
import logging

import uiautomator2 as u2

from services.node_cache import SmartNavigator, NodeCache
from services.ocr import ocr_image, find_text

logger = logging.getLogger(__name__)


class MomentsService:
    """
    朋友圈服务 - 集成读取和发布功能

    使用 SmartNavigator 实现智能导航：
    1. 优先使用缓存的节点位置
    2. OCR 兜底识别
    3. 页面状态自动检测
    """

    # 等待时间配置
    PAGE_WAIT = 1.5
    LOAD_WAIT = 2.0

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.navigator = SmartNavigator(device)
        self.cache = self.navigator.cache

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
            self.navigator.device = self.device
            self.cache.device = self.device
        return self.device

    def ensure_initialized(self):
        """确保节点缓存已初始化"""
        self.connect()
        self.navigator.ensure_cache()

    # ==================== 读取朋友圈 ====================

    def read_moments(self, date_str: str = None) -> List[dict]:
        """
        读取朋友圈内容

        Args:
            date_str: 日期筛选，格式 YYYY-MM-DD，None 表示今天

        Returns:
            朋友圈任务列表
        """
        self.ensure_initialized()

        if date_str is None:
            date_str = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"读取朋友圈: {date_str}")

        # 导航到"我的朋友圈"（通过我页面）
        if not self._navigate_to_my_moments():
            logger.error("无法导航到我的朋友圈")
            return []

        # 收集朋友圈数据
        tasks = self._collect_moments(date_str)

        logger.info(f"读取完成: {len(tasks)} 条")
        return tasks

    def _navigate_to_my_moments(self) -> bool:
        """
        导航到我的朋友圈

        Flow: 首页 → 我(tab) → 个人主页 → 朋友圈

        Returns:
            是否成功
        """
        logger.info("导航到我的朋友圈...")

        # 1. 确保在主页（发现页内容）
        self.navigator.cache._navigate_to_main()
        time.sleep(1)

        # 2. 点击"我" tab
        if not self.cache.click('nav_me'):
            logger.error("无法点击我 tab")
            return False
        time.sleep(self.PAGE_WAIT)

        # 3. 点击"朋友圈"入口（在个人主页）
        if not self.cache.click('me_sns_entry'):
            logger.warning("无法点击朋友圈，使用 OCR")
            if not self._ocr_click('朋友圈'):
                return False
        time.sleep(self.LOAD_WAIT)

        logger.info("成功到达我的朋友圈")
        return True

    def _navigate_to_sns_publish(self) -> bool:
        """
        导航到朋友圈发布页

        Flow: 首页 → 发现 → 朋友圈 → 相机图标

        Returns:
            是否成功
        """
        logger.info("导航到朋友圈发布页...")

        # 1. 确保在主页
        self.navigator.cache._navigate_to_main()
        time.sleep(1)

        # 2. 点击"发现" tab
        if not self.cache.click('nav_discover'):
            logger.error("无法点击发现 tab")
            return False
        time.sleep(self.PAGE_WAIT)

        # 3. 点击"朋友圈"入口
        if not self.cache.click('discover_sns_entry'):
            logger.warning("无法点击朋友圈入口，使用 OCR")
            if not self._ocr_click('朋友圈'):
                return False
        time.sleep(self.LOAD_WAIT)

        # 4. 点击右上角相机图标
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)

        camera_x = int(width * 0.88)
        camera_y = int(height * 0.05)
        self.device.click(camera_x, camera_y)
        time.sleep(self.LOAD_WAIT)

        logger.info("成功到达发布页")
        return True

    def _collect_moments(self, date_str: str) -> List[dict]:
        """
        收集朋友圈数据

        Args:
            date_str: 日期字符串

        Returns:
            任务列表
        """
        tasks = []
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        # 日期显示映射
        date_display = self._format_date_display(target_date)

        # 先滑动到目标日期附近
        found_date = False
        for i in range(20):
            temp_path = os.path.join(tempfile.gettempdir(), f'moments_{i}.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            texts = [r.text for r in results]

            logger.debug(f"[{i}] OCR: {texts[:5]}...")

            # 检查目标日期
            if date_display in texts:
                logger.info(f"找到日期: {date_display}")
                found_date = True
                break

            # 检查是否到尽头
            if '更早' in texts:
                logger.info("已到尽头")
                break

            # 上滑
            self.device.swipe(720, 1500, 720, 500, 0.5)
            time.sleep(self.LOAD_WAIT)

        if not found_date:
            return tasks

        # 解析该日期的朋友圈内容
        # 向上滑动，逐条收集
        for scroll_i in range(10):
            temp_path = os.path.join(tempfile.gettempdir(), f'moment_detail_{scroll_i}.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)

            # 提取文本内容
            texts = [r.text for r in results]

            # 查找日期标签判断是否还在目标日期
            current_date_found = any(date_display in t for t in texts)
            if not current_date_found:
                logger.info("已超出目标日期范围")
                break

            # 解析单条朋友圈
            task = self._parse_single_moment(results)
            if task:
                tasks.append(task)
                logger.info(f"解析朋友圈: {task.get('text', '')[:30]}...")

            # 上滑继续
            self.device.swipe(720, 1500, 720, 500, 0.5)
            time.sleep(self.LOAD_WAIT)

        return tasks

    def _parse_single_moment(self, ocr_results) -> Optional[dict]:
        """
        解析单条朋友圈

        Args:
            ocr_results: OCR 识别结果

        Returns:
            朋友圈数据字典
        """
        if not ocr_results:
            return None

        # 按 Y 坐标分组（同一高度的内容属于同一条朋友圈）
        items_by_y = {}
        for r in ocr_results:
            y_bucket = (r.center_y // 100) * 100  # 按 100px 分组
            if y_bucket not in items_by_y:
                items_by_y[y_bucket] = []
            items_by_y[y_bucket].append(r)

        # 排序 Y 坐标
        sorted_y = sorted(items_by_y.keys())

        # 提取文本
        texts = []
        for y in sorted_y:
            items = items_by_y[y]
            # 同一行的文本按 X 排序后拼接
            items.sort(key=lambda x: x.center_x)
            line_text = ' '.join([r.text for r in items])
            texts.append(line_text)

        full_text = '\n'.join(texts)

        # 跳过日期标签、系统提示等
        skip_keywords = ['今天', '昨天', '前天', '更早', '分钟前', '小时前',
                         '刚刚', '提醒', '通知', '朋友圈']
        for skip in skip_keywords:
            if full_text.startswith(skip) or skip in full_text[:10]:
                return None

        if len(full_text.strip()) < 2:
            return None

        return {
            'task_id': f"moment_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            'text': full_text.strip(),
            'media_count': 0,  # TODO: 通过图片数量判断
            'created_at': datetime.now().isoformat(),
            'status': 'read',
        }

    def _format_date_display(self, target: datetime.date) -> str:
        """格式化日期显示"""
        today = datetime.now().date()
        if target == today:
            return '今天'
        elif target == today - timedelta(days=1):
            return '昨天'
        elif target == today - timedelta(days=2):
            return '前天'
        else:
            return target.strftime('%Y-%m-%d')

    def _ocr_click(self, keyword: str) -> bool:
        """OCR 查找并点击"""
        temp_path = os.path.join(tempfile.gettempdir(), 'ocr_click.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if keyword in r.text:
                self.device.click(r.center_x, r.center_y)
                logger.info(f"OCR 点击 {keyword}: ({r.center_x}, {r.center_y})")
                return True

        logger.warning(f"OCR 未找到: {keyword}")
        return False

    # ==================== 发布朋友圈 ====================

    def publish_moments(self, text: str, media_paths: List[str] = None) -> bool:
        """
        发布朋友圈

        Args:
            text: 文本内容
            media_paths: 媒体文件路径列表（本地路径）

        Returns:
            是否成功
        """
        self.ensure_initialized()
        logger.info(f"发布朋友圈: {text[:30]}...")

        # 1. 导航到发布页
        if not self._navigate_to_sns_publish():
            logger.error("无法导航到发布页")
            return False

        # 2. 选择媒体（如有）
        if media_paths:
            if not self._select_media(media_paths):
                logger.warning("媒体选择失败")

        # 3. 输入文本
        if not self._input_text(text):
            logger.error("文本输入失败")
            return False

        # 4. 点击发表
        if not self._click_publish():
            logger.error("点击发表失败")
            return False

        # 5. 等待发布
        time.sleep(3)

        logger.info("发布成功")
        return True

    def _select_media(self, media_paths: List[str]) -> bool:
        """
        选择媒体文件

        Args:
            media_paths: 媒体文件本地路径列表

        Returns:
            是否成功
        """
        logger.info(f"选择媒体: {len(media_paths)} 个")

        # 1. 点击"从相册选择"
        if not self._click_by_text('从相册选择'):
            # 尝试点击"相册"
            if not self._click_by_text('相册'):
                logger.warning("无法点击相册选择")
                return False
        time.sleep(1)

        # 2. 等待相册选择器加载
        # 3. 选择文件夹（通常第一个或根据时间排序）
        # 这里简化处理，选择最近的文件夹

        # 4. 选择具体媒体
        # 媒体通常在网格中，按位置点击
        for i, path in enumerate(media_paths[:9]):  # 最多选9张
            # 计算网格位置
            col = i % 3
            row = i // 3

            width = self.device.info.get('displayWidth', 1440)
            height = self.device.info.get('displayHeight', 3200)

            # 媒体网格位置（假设从 Y=500 开始）
            media_x = width // 6 + col * (width // 3)
            media_y = 700 + row * (width // 3)

            self.device.click(media_x, media_y)
            time.sleep(0.3)

        # 5. 点击确定/完成
        if not self._click_by_text('完成'):
            if not self._click_by_text('确定'):
                if not self._click_by_text('确定'):
                    # 使用固定位置
                    width = self.device.info.get('displayWidth', 1440)
                    self.device.click(width - 100, 200)
        time.sleep(0.5)

        return True

    def _click_by_text(self, keyword: str) -> bool:
        """通过文字查找并点击"""
        temp_path = os.path.join(tempfile.gettempdir(), 'find_click.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if keyword in r.text:
                self.device.click(r.center_x, r.center_y)
                logger.info(f"点击 {keyword}: ({r.center_x}, {r.center_y})")
                return True
        return False

    def _input_text(self, text: str) -> bool:
        """输入文本"""
        logger.info(f"输入文本: {text[:20]}...")

        # 使用 OCR 找到输入框位置
        temp_path = os.path.join(tempfile.gettempdir(), 'input_text.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        # 查找"这一刻的想法"或"说点什么"
        clicked = False
        for r in results:
            if '想法' in r.text or '说点' in r.text or '分享' in r.text:
                self.device.click(r.center_x, r.center_y)
                clicked = True
                logger.info(f"点击输入框: ({r.center_x}, {r.center_y})")
                time.sleep(0.5)
                break

        if not clicked:
            # 使用默认位置（屏幕中央偏上）
            width = self.device.info.get('displayWidth', 1440)
            height = self.device.info.get('displayHeight', 3200)
            self.device.click(width // 2, height // 3)
            time.sleep(0.5)

        # 输入文本
        safe_text = text.replace('\n', ' ').replace('"', ' ')
        self.device.shell(f'input text "{safe_text}"')
        time.sleep(0.5)

        return True

    def _click_publish(self) -> bool:
        """点击发表按钮"""
        # 方法1: 使用缓存
        if self.cache.click('publish_send'):
            logger.info("缓存点击发表")
            return True

        # 方法2: OCR 查找
        temp_path = os.path.join(tempfile.gettempdir(), 'publish_btn.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['发表', '发布']):
                self.device.click(r.center_x, r.center_y)
                logger.info(f"OCR 点击发表: {r.text}")
                return True

        # 方法3: 使用固定坐标（右上角）
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        publish_x = int(width * 0.85)
        publish_y = int(height * 0.12)
        self.device.click(publish_x, publish_y)
        logger.info(f"坐标点击发表: ({publish_x}, {publish_y})")

        return True

    def confirm_dialog(self) -> bool:
        """确认对话框"""
        # OCR 查找确定按钮
        temp_path = os.path.join(tempfile.gettempdir(), 'confirm.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['确定', '是', 'ok']):
                self.device.click(r.center_x, r.center_y)
                logger.info(f"点击确定: {r.text}")
                return True

        return False

    def save_tasks(self, tasks: List[dict], filepath: str = None) -> bool:
        """
        保存任务到文件

        Args:
            tasks: 任务列表
            filepath: 文件路径，默认 data/moments/tasks_YYYY-MM-DD.json

        Returns:
            是否成功
        """
        if not filepath:
            date_str = datetime.now().strftime('%Y-%m-%d')
            filepath = f'data/moments/tasks_{date_str}.json'

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(tasks, f, ensure_ascii=False, indent=2)
            logger.info(f"任务已保存: {filepath}")
            return True
        except Exception as e:
            logger.error(f"保存任务失败: {e}")
            return False


def main():
    """主函数"""
    import sys

    if len(sys.argv) < 2:
        print("""
朋友圈服务 CLI

用法:
    python moments_service.py read [日期]     读取朋友圈
    python moments_service.py publish <文本>  发布朋友圈
    python moments_service.py init             初始化/更新节点缓存

示例:
    python moments_service.py read             # 读取今天的朋友圈
    python moments_service.py read 2026-05-01 # 读取指定日期的朋友圈
    python moments_service.py publish "测试内容" # 发布朋友圈
    python moments_service.py init             # 重新初始化节点缓存
""")
        return

    command = sys.argv[1]

    if command == 'init':
        print("=== 初始化节点缓存 ===")
        service = MomentsService()
        service.connect()
        service.ensure_initialized()
        service.cache.dump()
        print("初始化完成")

    elif command == 'read':
        print("=== 读取朋友圈 ===")
        service = MomentsService()
        service.connect()
        service.ensure_initialized()

        date_str = sys.argv[2] if len(sys.argv) > 2 else None
        if date_str:
            print(f"读取日期: {date_str}")
        else:
            date_str = datetime.now().strftime('%Y-%m-%d')
            print(f"读取日期: {date_str} (今天)")

        # 导航到我的朋友圈
        if not service._navigate_to_my_moments():
            print("导航失败")
            return

        # 收集朋友圈
        tasks = service._collect_moments(date_str)
        print(f"\n收集到 {len(tasks)} 条朋友圈")

        # 保存
        if tasks:
            service.save_tasks(tasks)
            print(f"任务已保存")

    elif command == 'publish':
        if len(sys.argv) < 3:
            print("错误: 需要提供文本内容")
            print("用法: python moments_service.py publish <文本>")
            return

        text = sys.argv[2]
        media_paths = sys.argv[3:] if len(sys.argv) > 3 else None

        print(f"=== 发布朋友圈 ===")
        print(f"文本: {text}")
        if media_paths:
            print(f"媒体: {media_paths}")

        service = MomentsService()
        service.connect()
        service.ensure_initialized()

        result = service.publish_moments(text, media_paths)
        print(f"\n发布结果: {'成功' if result else '失败'}")

    else:
        print(f"未知命令: {command}")
        print("用法: python moments_service.py [read|publish|init]")


if __name__ == '__main__':
    main()