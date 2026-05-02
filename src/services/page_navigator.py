"""
页面导航模块

基于坐标的页面导航，支持状态检测和中断恢复
"""

import time
from typing import Optional, Tuple, List, Callable
import logging

from models.moment import PageState, CalibrationData
from utils.adb import ADB, tap_ratio, swipe_ratio
from services.page_detector import PageDetector

logger = logging.getLogger(__name__)


class PageNavigator:
    """页面导航器"""

    # 导航超时时间（秒）
    NAVIGATE_TIMEOUT = 30

    # 点击后等待时间
    CLICK_WAIT = 1.5

    # 滑动等待时间
    SWIPE_WAIT = 0.5

    # 状态转换映射（哪些转换是合法的）
    STATE_TRANSITIONS = {
        # 从主页可以到达
        PageState.MAIN_HOME: {PageState.DISCOVER, PageState.ME},
        # 从发现页可以到达
        PageState.DISCOVER: {PageState.MY_MOMENTS, PageState.MAIN_HOME},
        # 从我页面可以到达
        PageState.ME: {PageState.ALBUM, PageState.MY_MOMENTS, PageState.MAIN_HOME},
        # 从相册页可以到达
        PageState.ALBUM: {PageState.MY_MOMENTS, PageState.ME},
        # 我的朋友圈页面
        PageState.MY_MOMENTS: {
            PageState.DISCOVER, PageState.ALBUM_SELECT,
            PageState.MEDIA_GALLERY, PageState.POST_EDIT, PageState.ME
        },
        # 发布编辑页
        PageState.POST_EDIT: {PageState.MY_MOMENTS},
        # 媒体选择页
        PageState.MEDIA_GALLERY: {PageState.POST_EDIT, PageState.ALBUM_SELECT},
        # 文件夹页
        PageState.FOLDER: {PageState.MEDIA_GALLERY},
    }

    def __init__(self, adb: ADB, calibration: CalibrationData, detector: Optional[PageDetector] = None):
        """
        初始化导航器

        Args:
            adb: ADB 实例
            calibration: 校准数据
            detector: 页面检测器（可选）
        """
        self.adb = adb
        self.calibration = calibration
        self.detector = detector or PageDetector(adb)
        self.screen_width = calibration.screen_width
        self.screen_height = calibration.screen_height
        self._last_valid_state = PageState.UNKNOWN

    def _is_valid_transition(self, from_state: PageState, to_state: PageState) -> bool:
        """
        检查状态转换是否合法

        Args:
            from_state: 当前状态
            to_state: 目标状态

        Returns:
            是否合法
        """
        # UNKNOWN 状态可以从任何状态到达
        if from_state == PageState.UNKNOWN:
            return True

        # 任何状态都可以回到 UNKNOWN（页面丢失）
        if to_state == PageState.UNKNOWN:
            return True

        # 相同状态总是合法的
        if from_state == to_state:
            return True

        # 检查转换映射
        allowed = self.STATE_TRANSITIONS.get(from_state, set())
        return to_state in allowed

    def _validate_transition(self, from_state: PageState, to_state: PageState) -> bool:
        """
        验证状态转换，记录无效转换

        Args:
            from_state: 当前状态
            to_state: 目标状态

        Returns:
            是否合法
        """
        if self._is_valid_transition(from_state, to_state):
            self._last_valid_state = from_state
            return True

        logger.warning(f"检测到异常状态转换: {from_state} -> {to_state}")
        return False

    def tap(self, x_ratio: float, y_ratio: float) -> bool:
        """
        点击相对坐标

        Args:
            x_ratio: X 比例 (0-1)
            y_ratio: Y 比例 (0-1)

        Returns:
            是否成功
        """
        x, y = tap_ratio(x_ratio, y_ratio, self.screen_width, self.screen_height)
        success = self.adb.tap(x, y)
        if success:
            time.sleep(self.CLICK_WAIT)
        return success

    def tap_absolute(self, x: int, y: int) -> bool:
        """
        点击绝对坐标

        Args:
            x: X 坐标
            y: Y 坐标

        Returns:
            是否成功
        """
        success = self.adb.tap(x, y)
        if success:
            time.sleep(self.CLICK_WAIT)
        return success

    def swipe(self, x1: float, y1: float, x2: float, y2: float, duration: int = 300) -> bool:
        """
        滑动

        Args:
            x1, y1: 起始相对坐标
            x2, y2: 结束相对坐标
            duration: 持续时间（毫秒）

        Returns:
            是否成功
        """
        coords = swipe_ratio(x1, y1, x2, y2, self.screen_width, self.screen_height, duration)
        success = self.adb.swipe(*coords)
        if success:
            time.sleep(self.SWIPE_WAIT)
        return success

    def long_press(self, x_ratio: float, y_ratio: float, duration: int = 1000) -> bool:
        """
        长按

        Args:
            x_ratio: X 比例 (0-1)
            y_ratio: Y 比例 (0-1)
            duration: 持续时间（毫秒）

        Returns:
            是否成功
        """
        x, y = tap_ratio(x_ratio, y_ratio, self.screen_width, self.screen_height)
        success = self.adb.long_press(x, y, duration)
        if success:
            time.sleep(self.CLICK_WAIT)
        return success

    def press_back(self) -> bool:
        """按返回键"""
        return self.adb.press_back()

    def press_home(self) -> bool:
        """按 Home 键"""
        return self.adb.press_home()

    # ========== 导航到特定页面 ==========

    def go_to_main_home(self) -> bool:
        """导航到微信主页"""
        current = self.detector.capture_and_detect()
        if current == PageState.MAIN_HOME:
            logger.info("已在微信主页")
            return True

        # 如果在其他页面，尝试按返回键直到到达主页
        for _ in range(10):
            if self.detector.capture_and_detect() == PageState.MAIN_HOME:
                return True
            self.press_back()
            time.sleep(1)

        # 仍然不在主页，尝试启动微信
        logger.warning("无法通过返回键回到主页，尝试启动微信")
        self.adb.start_app('com.tencent.mm')
        time.sleep(2)
        return self.detector.capture_and_detect() == PageState.MAIN_HOME

    def go_to_discover(self) -> bool:
        """导航到发现页"""
        # 确保在主页
        if not self.go_to_main_home():
            return False

        # 点击发现 tab
        discover_coords = self.calibration.get_nav_coords('discover')
        return self.tap_absolute(*discover_coords)

    def go_to_me(self) -> bool:
        """导航到我页面"""
        # 确保在主页
        if not self.go_to_main_home():
            return False

        # 点击"我" tab
        me_coords = self.calibration.get_nav_coords('me')
        return self.tap_absolute(*me_coords)

    def go_to_sns_entry(self) -> bool:
        """导航到朋友圈入口（从"我"页面）"""
        # 确保在"我"页面
        current = self.detector.capture_and_detect()
        if current != PageState.ME:
            if not self.go_to_me():
                return False

        # 点击"朋友圈"入口
        sns_coords = self.calibration.sns_entry
        return self.tap_absolute(*sns_coords)

    def go_to_album(self) -> bool:
        """导航到相册页面（从"我"页面）"""
        # 确保在"我"页面
        current = self.detector.capture_and_detect()
        if current != PageState.ME:
            if not self.go_to_me():
                return False

        # 点击"朋友圈"入口
        return self.go_to_sns_entry()

    def go_to_my_moments(self) -> bool:
        """导航到"我的朋友圈"页面"""
        # 先到相册页
        if not self.go_to_album():
            return False

        # 等待相册页加载
        time.sleep(1.5)

        # 点击右上角"我的朋友圈"
        # 根据分辨率计算位置
        my_sns_x = int(self.screen_width * 0.85)
        my_sns_y = int(self.screen_height * 0.05)
        return self.tap_absolute(my_sns_x, my_sns_y)

    def go_to_moments(self) -> bool:
        """导航到朋友圈页面（从发现页）"""
        # 确保在发现页
        current = self.detector.capture_and_detect()
        if current != PageState.DISCOVER:
            if not self.go_to_discover():
                return False

        # 点击"朋友圈"
        # 朋友圈入口位置（需要根据实际调整）
        sns_x = self.screen_width // 2
        sns_y = int(self.screen_height * 0.10)
        return self.tap_absolute(sns_x, sns_y)

    def go_to_publish_camera(self) -> bool:
        """导航到发布页相机入口（从朋友圈页面）"""
        # 确保在朋友圈页面
        current = self.detector.capture_and_detect()
        if current != PageState.MY_MOMENTS:
            if not self.go_to_my_moments():
                return False

        # 点击右上角相机图标
        # 根据分辨率计算位置
        camera_x = int(self.screen_width * 0.9)
        camera_y = int(self.screen_height * 0.06)
        return self.tap_absolute(camera_x, camera_y)

    def scroll_up(self, distance: float = 0.5) -> bool:
        """
        向上滑动（加载更多）

        Args:
            distance: 滑动距离比例 (0-1)

        Returns:
            是否成功
        """
        # 从下往上滑
        return self.swipe(0.5, 0.8, 0.5, 0.8 - distance)

    def scroll_down(self, distance: float = 0.5) -> bool:
        """
        向下滑动

        Args:
            distance: 滑动距离比例 (0-1)

        Returns:
            是否成功
        """
        # 从上往下滑
        return self.swipe(0.5, 0.2, 0.5, 0.2 + distance)

    def ensure_state(self, target_state: PageState, navigate_func: Optional[Callable[[], bool]] = None) -> bool:
        """
        确保到达目标页面状态

        Args:
            target_state: 目标状态
            navigate_func: 如果不在目标状态，执行的导航函数

        Returns:
            是否成功
        """
        current = self.detector.capture_and_detect()
        if current == target_state:
            logger.info(f"已在目标页面: {target_state}")
            return True

        if navigate_func is None:
            logger.warning(f"无法从 {current} 导航到 {target_state}，没有提供导航函数")
            return False

        logger.info(f"当前页面 {current}，需要导航到 {target_state}")

        # 执行导航
        success = navigate_func()
        if not success:
            return False

        # 验证状态转换
        new_state = self.detector.capture_and_detect()
        if new_state == target_state:
            return True

        # 记录异常转换
        self._validate_transition(current, new_state)

        # 如果仍不在目标状态，尝试等待
        if new_state != target_state:
            for _ in range(3):
                time.sleep(1)
                new_state = self.detector.capture_and_detect()
                if new_state == target_state:
                    return True

        logger.warning(f"导航后页面状态异常: 期望 {target_state}，实际 {new_state}")
        return False

    def navigate_with_state_check(self, target_state: PageState, navigate_func: Callable[[], bool]) -> bool:
        """
        带状态检查的导航（包装导航函数）

        Args:
            target_state: 目标状态
            navigate_func: 导航函数

        Returns:
            是否成功
        """
        before_state = self.detector.capture_and_detect()

        # 执行导航
        success = navigate_func()
        if not success:
            return False

        # 验证状态转换
        after_state = self.detector.capture_and_detect()

        # 如果状态没变但返回成功，可能需要等待
        if before_state == after_state and before_state != target_state:
            for _ in range(5):
                time.sleep(1)
                after_state = self.detector.capture_and_detect()
                if after_state == target_state:
                    return True

        # 验证转换合法性
        self._validate_transition(before_state, after_state)

        return after_state == target_state


def create_navigator(adb: ADB, calibration: CalibrationData) -> PageNavigator:
    """
    创建导航器的便捷函数

    Args:
        adb: ADB 实例
        calibration: 校准数据

    Returns:
        PageNavigator 实例
    """
    detector = PageDetector(adb)
    return PageNavigator(adb, calibration, detector)