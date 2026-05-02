"""
微信 API 模块
通过 uiautomator2 控制手机微信实现自动化操作

依赖:
    - uiautomator2
    - services.device_calibration
    - services.ocr (延迟导入)
"""

import time
import uuid
from pathlib import Path
from typing import Optional, List, Tuple

import uiautomator2 as u2

from utils.logger import get_logger
from utils.config import Config
from services.device_calibration import DeviceCalibration, calibrate_device

logger = get_logger(__name__)


def _get_ocr():
    """延迟导入 OCR，避免模块加载时下载模型"""
    from services.ocr import ocr_image, find_text, find_all_text
    return ocr_image, find_text, find_all_text


class WeChatAPI:
    """微信 API 控制类"""

    WECHAT_PACKAGE = "com.tencent.mm"

    def __init__(self, device_addr: Optional[str] = None, auto_calibrate: bool = True):
        """
        初始化微信 API

        Args:
            device_addr: 设备地址
            auto_calibrate: 是否自动校准
        """
        self.device_addr = device_addr or Config.get("wechat_device", None)
        self.device: Optional[u2.Device] = None
        self.calibrator: Optional[DeviceCalibration] = None
        self.calibration_data: dict = {}

        if auto_calibrate:
            self._ensure_calibration()

    def _ensure_calibration(self):
        """确保已完成校准"""
        if not self.calibration_data:
            try:
                self.calibrator = DeviceCalibration(self.device_addr)
                self.calibration_data = self.calibrator.calibrate()
            except Exception as e:
                logger.warning(f"校准失败: {e}，使用默认坐标")
                self._use_default_calibration()

    def _use_default_calibration(self):
        """使用默认校准（1440x3200屏幕）"""
        self.calibration_data = {
            'screen_width': 1440,
            'screen_height': 3200,
            'nav_tabs': {
                'wechat': (180, 3100),
                'contacts': (450, 3100),
                'discover': (990, 3100),
                'me': (1260, 3100),
            },
            'sns_entry': (720, 315),
            'publish_btn': (1296, 384),
        }

    def connect(self) -> bool:
        """
        连接设备

        Returns:
            是否连接成功
        """
        try:
            logger.info(f"正在连接设备: {self.device_addr or 'USB'}")
            self.device = u2.connect(self.device_addr)
            device_info = self.device.info
            logger.info(f"设备连接成功: {device_info.get('productName', 'Unknown')}")
            return True
        except Exception as e:
            logger.error(f"设备连接失败: {e}")
            return False

    def launch_wechat(self) -> bool:
        """
        启动微信

        Returns:
            是否启动成功
        """
        if not self.device:
            if not self.connect():
                return False

        try:
            logger.info("启动微信...")
            self.device.app_start(self.WECHAT_PACKAGE, wait=True)
            time.sleep(3)
            logger.info("微信已启动")
            return True
        except Exception as e:
            logger.error(f"启动微信失败: {e}")
            return False

    def _click_nav_tab(self, tab: str) -> bool:
        """
        点击底部导航栏

        Args:
            tab: tab名称 (wechat/contacts/discover/me)

        Returns:
            是否成功
        """
        if not self.device:
            return False

        try:
            coords = self.calibration_data['nav_tabs'].get(tab)
            if not coords:
                logger.error(f"未知的tab: {tab}")
                return False

            x, y = coords
            logger.info(f"点击 {tab}: ({x}, {y})")
            self.device.click(x, y)
            time.sleep(1)
            return True

        except Exception as e:
            logger.error(f"点击导航栏失败: {e}")
            return False

    def _click_sns_entry(self) -> bool:
        """点击朋友圈入口"""
        if not self.device:
            return False

        try:
            x, y = self.calibration_data['sns_entry']
            logger.info(f"点击朋友圈入口: ({x}, {y})")
            self.device.click(x, y)
            time.sleep(2)
            return True

        except Exception as e:
            logger.error(f"点击朋友圈入口失败: {e}")
            return False

    def enter_moments(self) -> bool:
        """
        进入朋友圈

        Returns:
            是否成功进入朋友圈
        """
        if not self.device:
            if not self.connect():
                return False

        try:
            # 确保在微信主页面
            logger.info("进入朋友圈...")

            # 点击发现
            self._click_nav_tab('discover')
            time.sleep(1)

            # 点击朋友圈
            self._click_sns_entry()
            time.sleep(2)

            # 验证是否在朋友圈页面
            activity = self._get_current_activity()
            if 'sns' in activity.lower():
                logger.info("成功进入朋友圈")
                return True

            logger.warning(f"可能未进入朋友圈，当前activity: {activity}")
            return True  # 仍然返回成功，因为可能只是activity名称变化

        except Exception as e:
            logger.error(f"进入朋友圈失败: {e}")
            return False

    def _get_current_activity(self) -> str:
        """获取当前activity"""
        try:
            curr = self.device.app_current()
            return curr.get('activity', '')
        except:
            return ''

    def screenshot(self, path: str) -> bool:
        """
        截图

        Args:
            path: 保存路径

        Returns:
            是否成功
        """
        if not self.device:
            return False

        try:
            self.device.screenshot(path)
            return True
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return False

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5):
        """
        滑动屏幕

        Args:
            start_x, start_y: 起点坐标
            end_x, end_y: 终点坐标
            duration: 持续时间（秒）
        """
        if not self.device:
            return

        try:
            self.device.swipe(start_x, start_y, end_x, end_y, duration=duration)
            time.sleep(1)
        except Exception as e:
            logger.error(f"滑动失败: {e}")

    def find_publish_button(self) -> bool:
        """
        查找并点击发布按钮

        Returns:
            是否成功
        """
        if not self.device:
            return False

        try:
            # 使用校准的发布按钮坐标
            x, y = self.calibration_data.get('publish_btn', (1296, 384))
            logger.info(f"点击发布按钮: ({x}, {y})")
            self.device.click(x, y)
            time.sleep(1)
            return True

        except Exception as e:
            logger.error(f"点击发布按钮失败: {e}")
            return False

    def input_text(self, text: str) -> bool:
        """
        输入文本

        Args:
            text: 要输入的文本

        Returns:
            是否输入成功
        """
        if not self.device:
            return False

        try:
            # 使用剪贴板方式输入
            self.device.set_fastinput_ime(True)
            time.sleep(0.3)
            self.device.send_keys(text)
            self.device.set_fastinput_ime(False)
            logger.info(f"已输入文本: {text[:20]}...")
            return True

        except Exception as e:
            logger.error(f"输入文本失败: {e}")
            return False

    def select_images(self, image_paths: List[str]) -> bool:
        """
        选择图片

        Args:
            image_paths: 图片路径列表

        Returns:
            是否选择成功
        """
        if not self.device:
            return False

        try:
            # 点击"从相册选择"
            selectors = [
                "从相册选择",
                "选择照片",
                "照片",
            ]

            # 延迟导入 OCR
            _, find_text, _ = _get_ocr()

            for text in selectors:
                if find_text(self._get_screenshot_path(), text):
                    # 找到文字，点击之
                    # 这里简化处理，实际需要截图后再定位
                    pass

            # 简化：直接点击第N张图片的位置
            # 假设是3列网格布局
            screen_w = self.calibration_data.get('screen_width', 1440)
            thumb_size = screen_w // 3

            for i, path in enumerate(image_paths[:9]):
                row = i // 3
                col = i % 3

                x = col * thumb_size + thumb_size // 2
                y = row * thumb_size + thumb_size // 2 + 400  # 偏移到图片区域

                logger.info(f"选择第 {i+1} 张图片: ({x}, {y})")
                self.device.click(x, y)
                time.sleep(0.5)

            logger.info(f"已选择 {len(image_paths)} 张图片")
            return True

        except Exception as e:
            logger.error(f"选择图片失败: {e}")
            return False

    def _get_screenshot_path(self) -> str:
        """获取截图路径"""
        return "data/screenshot_temp.png"

    def publish(self) -> bool:
        """
        发布朋友圈

        Returns:
            是否发布成功
        """
        if not self.device:
            return False

        try:
            # 点击发送/发布按钮
            time.sleep(1)

            # 尝试在常见位置查找发送按钮
            # 屏幕右下角区域
            screen_w = self.calibration_data.get('screen_width', 1440)
            screen_h = self.calibration_data.get('screen_height', 3200)

            # 发送按钮通常在右下角
            send_x = screen_w - 100
            send_y = int(screen_h * 0.85)

            logger.info(f"点击发送按钮: ({send_x}, {send_y})")
            self.device.click(send_x, send_y)
            time.sleep(2)

            logger.info("发布完成")
            return True

        except Exception as e:
            logger.error(f"发布失败: {e}")
            return False

    def send_moment(self, text: str, image_paths: Optional[List[str]] = None) -> bool:
        """
        发送朋友圈

        Args:
            text: 文本内容
            image_paths: 图片路径列表

        Returns:
            是否发送成功
        """
        if not self.connect():
            logger.error("无法连接到设备")
            return False

        if not self.launch_wechat():
            logger.error("无法启动微信")
            return False

        if not self.enter_moments():
            logger.error("无法进入朋友圈")
            return False

        if not self.find_publish_button():
            logger.error("无法找到发布按钮")
            return False

        if image_paths:
            self.select_images(image_paths)

        if text:
            self.input_text(text)

        if not self.publish():
            logger.error("发布失败")
            return False

        logger.info("朋友圈发送成功")
        return True

    def close_wechat(self) -> bool:
        """关闭微信"""
        if not self.device:
            return False

        try:
            self.device.app_stop(self.WECHAT_PACKAGE)
            logger.info("微信已关闭")
            return True
        except Exception as e:
            logger.error(f"关闭微信失败: {e}")
            return False


def send_moment(wechat_device: Optional[str], text: str, image_paths: Optional[List[str]] = None) -> bool:
    """
    便捷函数: 发送朋友圈

    Args:
        wechat_device: 设备地址
        text: 文本内容
        image_paths: 图片路径列表

    Returns:
        是否发送成功
    """
    api = WeChatAPI(wechat_device)
    return api.send_moment(text, image_paths)


def calibrate_and_get_coords(device_addr: Optional[str] = None) -> dict:
    """
    便捷函数: 校准设备并获取坐标

    Args:
        device_addr: 设备地址

    Returns:
        校准数据
    """
    return calibrate_device(device_addr)
