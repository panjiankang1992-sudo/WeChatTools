"""
设备校准模块
自动检测屏幕分辨率并生成微信界面元素的坐标

依赖:
    - uiautomator2 (设备连接)
"""

import json
import time
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from datetime import datetime

import uiautomator2 as u2

from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


class DeviceCalibration:
    """设备校准类"""

    # 底部导航栏配置
    NAV_TAB_COUNT = 4  # 微信、通讯录、发现、我
    NAV_BAR_HEIGHT_RATIO = 0.96875  # 导航栏距底部比例 (3100/3200)
    NAV_TAB_HEIGHT_RATIO = 0.96875  # tab高度位置比例

    # 发现页配置
    SNS_ENTRY_Y_RATIO = 0.098  # 朋友圈入口Y坐标比例 (315/3200)

    # 发布按钮配置
    PUBLISH_BTN_X_RATIO = 0.85  # 发布按钮X比例
    PUBLISH_BTN_Y_RATIO = 0.12  # 发布按钮Y比例

    def __init__(self, device_addr: Optional[str] = None):
        """
        初始化校准器

        Args:
            device_addr: 设备地址，None 表示 USB 连接
        """
        self.device_addr = device_addr
        self.device: Optional[u2.Device] = None
        self.calibration_data: Dict[str, Any] = {}
        self.calibration_file = Path("data/calibration.json")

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

    def get_screen_size(self) -> Tuple[int, int]:
        """
        获取屏幕分辨率

        Returns:
            (width, height)
        """
        if not self.device:
            raise RuntimeError("设备未连接")

        info = self.device.info
        width = info.get('displayWidth', 1440)
        height = info.get('displayHeight', 3200)
        return width, height

    def load_calibration(self) -> bool:
        """
        加载已有校准数据

        Returns:
            是否加载成功
        """
        if not self.calibration_file.exists():
            logger.info("无校准文件，需要重新校准")
            return False

        try:
            with open(self.calibration_file, 'r', encoding='utf-8') as f:
                self.calibration_data = json.load(f)

            # 获取当前屏幕分辨率
            current_w, current_h = self.get_screen_size()
            saved_w = self.calibration_data.get('screen_width', 0)
            saved_h = self.calibration_data.get('screen_height', 0)

            # 检查分辨率是否匹配
            if current_w != saved_w or current_h != saved_h:
                logger.warning(f"屏幕分辨率变化: {saved_w}x{saved_h} -> {current_w}x{current_h}")
                return False

            logger.info(f"加载校准数据成功: {saved_w}x{saved_h}")
            return True

        except Exception as e:
            logger.error(f"加载校准数据失败: {e}")
            return False

    def save_calibration(self) -> bool:
        """
        保存校准数据

        Returns:
            是否保存成功
        """
        try:
            self.calibration_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.calibration_file, 'w', encoding='utf-8') as f:
                json.dump(self.calibration_data, f, ensure_ascii=False, indent=2)

            logger.info(f"校准数据已保存: {self.calibration_file}")
            return True

        except Exception as e:
            logger.error(f"保存校准数据失败: {e}")
            return False

    def generate_calibration(self) -> Dict[str, Any]:
        """
        生成校准坐标

        Returns:
            校准数据字典
        """
        width, height = self.get_screen_size()
        logger.info(f"生成校准坐标: {width}x{height}")

        # 底部导航栏坐标计算
        # 4个tab等宽分布，每个tab中心点计算
        nav_y = int(height * self.NAV_BAR_HEIGHT_RATIO)

        tab_positions = {}
        for i, name in enumerate(['wechat', 'contacts', 'discover', 'me']):
            # 计算每个tab的中心X坐标
            # tab宽度 = width / 4
            # tab中心 = (i + 0.5) * tab_width = (i + 0.5) * width / 4
            tab_x = int((i + 0.5) * width / self.NAV_TAB_COUNT)
            tab_positions[name] = (tab_x, nav_y)

        # 朋友圈入口坐标
        sns_entry_y = int(height * self.SNS_ENTRY_Y_RATIO)
        sns_entry_x = width // 2  # 居中

        # 发布按钮坐标 (右上角)
        publish_x = int(width * self.PUBLISH_BTN_X_RATIO)
        publish_y = int(height * self.PUBLISH_BTN_Y_RATIO)

        # 构建校准数据
        calibration = {
            'screen_width': width,
            'screen_height': height,
            'nav_tabs': {
                'wechat': tab_positions['wechat'],
                'contacts': tab_positions['contacts'],
                'discover': tab_positions['discover'],
                'me': tab_positions['me'],
            },
            'sns_entry': (sns_entry_x, sns_entry_y),
            'publish_btn': (publish_x, publish_y),
            'timestamp': datetime.now().isoformat(),
        }

        logger.info(f"校准数据: {calibration}")
        return calibration

    def calibrate(self, force: bool = False) -> Dict[str, Any]:
        """
        执行校准

        Args:
            force: 是否强制重新校准

        Returns:
            校准数据
        """
        # 连接设备
        if not self.connect():
            raise RuntimeError("设备连接失败")

        # 尝试加载已有校准
        if not force and self.load_calibration():
            return self.calibration_data

        # 生成新校准
        self.calibration_data = self.generate_calibration()

        # 保存
        self.save_calibration()

        return self.calibration_data

    def get_coords(self, key: str) -> Tuple[int, int]:
        """
        获取指定元素的坐标

        Args:
            key: 元素键名
                - 'discover': 发现tab
                - 'sns_entry': 朋友圈入口
                - 'publish_btn': 发布按钮

        Returns:
            (x, y) 坐标
        """
        if not self.calibration_data:
            raise RuntimeError("请先执行 calibrate()")

        if key == 'discover':
            return self.calibration_data['nav_tabs']['discover']
        elif key == 'sns_entry':
            return self.calibration_data['sns_entry']
        elif key == 'publish_btn':
            return self.calibration_data['publish_btn']
        elif key in self.calibration_data['nav_tabs']:
            return self.calibration_data['nav_tabs'][key]
        else:
            raise ValueError(f"未知的坐标键: {key}")


def calibrate_device(device_addr: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    """
    便捷函数：校准设备

    Args:
        device_addr: 设备地址
        force: 是否强制重新校准

    Returns:
        校准数据
    """
    calibrator = DeviceCalibration(device_addr)
    return calibrator.calibrate(force=force)


if __name__ == "__main__":
    # 测试校准
    print("开始设备校准...")
    data = calibrate_device()
    print(f"校准完成: {json.dumps(data, indent=2)}")
