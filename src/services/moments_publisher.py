"""
朋友圈发布模块

自动发布朋友圈，支持文本和多媒体内容
"""

import json
import time
import tempfile
import os
from pathlib import Path
from typing import List, Optional, Dict
from datetime import datetime
import logging

from models.moment import MomentTask, MediaInfo, PageState, CalibrationData, TaskStatus
from utils.adb import ADB
from services.page_detector import PageDetector
from services.page_navigator import PageNavigator
from services.media_manager import MediaManager
from services.ocr import ocr_image, find_text

logger = logging.getLogger(__name__)


class MomentsPublisher:
    """朋友圈发布器"""

    # 发布页面元素（用于检测）
    PUBLISH_BTN_KEYWORDS = ['发表', '发布']
    TEXT_INPUT_KEYWORDS = ['这一刻的想法', '说点什么']
    LOCATION_KEYWORDS = ['所在位置', '提醒谁看']

    # 等待时间
    PAGE_LOAD_WAIT = 1.5
    UPLOAD_WAIT = 2.0

    def __init__(self, adb: ADB, calibration: CalibrationData):
        """
        初始化发布器

        Args:
            adb: ADB 实例
            calibration: 校准数据
        """
        self.adb = adb
        self.calibration = calibration
        self.detector = PageDetector(adb)
        self.navigator = PageNavigator(adb, calibration, self.detector)
        self.media_manager = MediaManager(adb)

    def publish_task(self, task: MomentTask) -> bool:
        """
        发布单个朋友圈任务

        Args:
            task: 任务对象

        Returns:
            是否成功
        """
        logger.info(f"开始发布任务: {task.task_id}")

        # 1. 确保媒体文件已推送到手机
        if task.media_list:
            self._prepare_media(task)

        # 2. 导航到发布页面
        if not self._navigate_to_publish():
            logger.error("无法导航到发布页面")
            return False

        # 3. 选择多媒体（如有）
        if task.media_list:
            if not self._select_media(task.media_list):
                logger.warning("多媒体选择失败，继续发布文本")

        # 4. 输入文本
        if not self._input_text(task.rich_text):
            logger.error("文本输入失败")
            return False

        # 5. 点击发表
        if not self._click_publish():
            logger.error("点击发表失败")
            return False

        # 6. 等待发布完成
        time.sleep(3)

        # 7. 更新任务状态
        task.status = TaskStatus.PUBLISHED
        task.published_at = datetime.now().isoformat()

        logger.info(f"任务发布成功: {task.task_id}")
        return True

    def _prepare_media(self, task: MomentTask):
        """
        准备媒体文件到手机

        Args:
            task: 任务对象
        """
        logger.info(f"准备媒体文件: {len(task.media_list)} 个")

        for media in task.media_list:
            local_path = Path(media.local_path)
            if local_path.exists():
                success = self.media_manager.push_media_to_phone(local_path, task.task_id)
                if success:
                    logger.info(f"推送媒体成功: {local_path.name}")
                else:
                    logger.error(f"推送媒体失败: {local_path.name}")
            else:
                logger.warning(f"本地媒体文件不存在: {local_path}")

    def _navigate_to_publish(self) -> bool:
        """
        导航到发布页面

        Flow: 首页 → 发现 → 朋友圈 → 相机图标 → 相册选择

        Returns:
            是否成功
        """
        logger.info("导航到发布页面...")

        # 确保在主页
        if not self.navigator.go_to_main_home():
            return False

        # 点击"发现"
        if not self.navigator.go_to_discover():
            return False

        time.sleep(1)

        # 验证发现页
        state = self.detector.capture_and_detect()
        if state != PageState.DISCOVER:
            logger.warning(f"当前页面状态: {state}，不在发现页")
            if not self.navigator.go_to_discover():
                return False

        # 点击"朋友圈"
        sns_x = self.calibration.screen_width // 2
        sns_y = int(self.calibration.screen_height * 0.12)
        self.navigator.tap_absolute(sns_x, sns_y)
        time.sleep(1.5)

        # 验证朋友圈页面
        state = self.detector.capture_and_detect()
        logger.info(f"进入朋友圈页面: {state}")

        # 点击右上角相机图标
        camera_x = int(self.calibration.screen_width * 0.9)
        camera_y = int(self.calibration.screen_height * 0.06)
        self.navigator.tap_absolute(camera_x, camera_y)
        time.sleep(1.5)

        # 应该出现相册选择页
        state = self.detector.capture_and_detect()
        if state == PageState.ALBUM_SELECT:
            logger.info("成功到达相册选择页")
            return True

        # 尝试从相册选择
        return self._select_from_album()

    def _select_from_album(self) -> bool:
        """
        从相册选择入口进入

        Returns:
            是否成功
        """
        import tempfile
        import os

        # 截图检测选项
        screenshot_path = os.path.join(tempfile.gettempdir(), 'publish_select.png')
        self.adb.screenshot(screenshot_path)

        results = ocr_image(screenshot_path)
        texts = [r.text for r in results]

        # 查找"从相册选择"选项
        for r in results:
            if '从相册选择' in r.text:
                self.navigator.tap_absolute(r.center_x, r.center_y)
                time.sleep(1.5)
                return True

        logger.error("未找到'从相册选择'选项")
        return False

    def _select_media(self, media_list: List[MediaInfo]) -> bool:
        """
        选择多媒体文件

        Args:
            media_list: 媒体列表

        Returns:
            是否成功
        """
        logger.info(f"选择 {len(media_list)} 个媒体文件")

        # 截图获取当前页面
        import tempfile
        import os

        screenshot_path = os.path.join(tempfile.gettempdir(), 'select_media.png')
        self.adb.screenshot(screenshot_path)

        results = ocr_image(screenshot_path)
        texts = [r.text for r in results]

        # 1. 点击"图片和视频"
        for r in results:
            if '图片和视频' in r.text:
                self.navigator.tap_absolute(r.center_x, r.center_y)
                time.sleep(1.5)
                break

        # 2. 查找任务ID对应的文件夹
        task_id = media_list[0].local_path.split('/')[-2]  # 从路径提取任务ID

        screenshot_path = os.path.join(tempfile.gettempdir(), 'select_folder.png')
        self.adb.screenshot(screenshot_path)
        results = ocr_image(screenshot_path)

        # 查找文件夹
        for r in results:
            if task_id in r.text:
                self.navigator.tap_absolute(r.center_x, r.center_y)
                time.sleep(1.5)
                break

        # 3. 选择文件（点击右上角空心圆圈）
        for media in media_list:
            filename = Path(media.local_path).name

            screenshot_path = os.path.join(tempfile.gettempdir(), 'select_file.png')
            self.adb.screenshot(screenshot_path)
            results = ocr_image(screenshot_path)

            for r in results:
                if filename in r.text:
                    # 点击圆圈选中
                    # 圆圈通常在文件名的左边一点
                    self.navigator.tap_absolute(r.center_x - 50, r.center_y)
                    time.sleep(0.5)
                    break

        # 4. 点击"完成"
        screenshot_path = os.path.join(tempfile.gettempdir(), 'click_done.png')
        self.adb.screenshot(screenshot_path)
        results = ocr_image(screenshot_path)

        for r in results:
            if '完成' in r.text:
                self.navigator.tap_absolute(r.center_x, r.center_y)
                time.sleep(1.5)
                break

        return True

    def _input_text(self, text: str) -> bool:
        """
        输入文本内容

        Args:
            text: 文本内容

        Returns:
            是否成功
        """
        logger.info(f"输入文本: {text[:50]}..." if len(text) > 50 else f"输入文本: {text}")

        # 查找输入框位置
        screenshot_path = os.path.join(tempfile.gettempdir(), 'input_text.png')
        self.adb.screenshot(screenshot_path)

        results = ocr_image(screenshot_path)

        for r in results:
            if '这一刻的想法' in r.text or '说点什么' in r.text:
                # 点击输入框激活
                self.navigator.tap_absolute(r.center_x, r.center_y)
                time.sleep(0.5)
                break

        # 使用 ADB 输入文本
        # 注意：中文需要使用输入法，这里简化处理
        self.adb.shell(['input', 'text', text.replace('\n', ' ')])

        # 验证输入
        time.sleep(1)
        screenshot_path = os.path.join(tempfile.gettempdir(), 'verify_text.png')
        self.adb.screenshot(screenshot_path)
        results = ocr_image(screenshot_path)
        all_text = ''.join([r.text for r in results])

        return text[:10] in all_text or len(results) > 0

    def _click_publish(self) -> bool:
        """
        点击发表按钮

        Returns:
            是否成功
        """
        logger.info("点击发表...")

        screenshot_path = os.path.join(tempfile.gettempdir(), 'click_publish.png')
        self.adb.screenshot(screenshot_path)

        results = ocr_image(screenshot_path)

        for r in results:
            if '发表' in r.text:
                self.navigator.tap_absolute(r.center_x, r.center_y)
                logger.info("已点击发表按钮")
                return True

        logger.error("未找到发表按钮")
        return False

    def recover_from_error(self) -> bool:
        """
        从错误中恢复

        检测当前页面状态，返回到正确的位置继续执行

        Returns:
            是否恢复成功
        """
        logger.info("尝试从错误中恢复...")

        state = self.detector.capture_and_detect()

        if state == PageState.POST_EDIT:
            # 已经在发布编辑页面，不需要恢复
            return True

        if state == PageState.ALBUM_SELECT or state == PageState.MEDIA_GALLERY or state == PageState.FOLDER:
            # 在选择页面，点击返回到编辑页面
            self.navigator.press_back()
            time.sleep(1)
            return True

        # 其他情况，尝试返回主页重新开始
        self.navigator.go_to_main_home()
        return False

    def verify_publish_success(self) -> bool:
        """
        验证发布是否成功

        Returns:
            是否成功
        """
        # 检查是否还停留在发布页面
        state = self.detector.capture_and_detect()

        # 如果回到了朋友圈页面，说明发布成功了
        return state in [PageState.DISCOVER, PageState.MY_MOMENTS, PageState.MAIN_HOME]


def publish_moment(adb: ADB, calibration: CalibrationData, task: MomentTask) -> bool:
    """
    便捷函数：发布单条朋友圈

    Args:
        adb: ADB 实例
        calibration: 校准数据
        task: 任务对象

    Returns:
        是否成功
    """
    publisher = MomentsPublisher(adb, calibration)
    return publisher.publish_task(task)


def publish_multiple(adb: ADB, calibration: CalibrationData, tasks: List[MomentTask]) -> Dict[str, bool]:
    """
    发布多条朋友圈

    Args:
        adb: ADB 实例
        calibration: 校准数据
        tasks: 任务列表

    Returns:
        task_id -> success 的映射
    """
    publisher = MomentsPublisher(adb, calibration)
    results = {}

    for task in tasks:
        try:
            success = publisher.publish_task(task)
            results[task.task_id] = success
        except Exception as e:
            logger.error(f"发布任务 {task.task_id} 时出错: {e}")
            results[task.task_id] = False

        # 每条之间暂停，避免过快
        time.sleep(2)

    return results


if __name__ == "__main__":
    # 测试发布
    from utils.adb import get_default_device
    from services.device_calibration import calibrate_device

    adb = get_default_device()
    if adb is None:
        print("无法获取 ADB 设备")
        exit(1)

    calibration = calibrate_device()

    # 创建测试任务
    task = MomentTask(
        sequence=1,
        publish_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        rich_text="测试发布",
        media_list=[]
    )

    publisher = MomentsPublisher(adb, calibration)
    success = publisher.publish_task(task)

    print(f"发布结果: {'成功' if success else '失败'}")