"""
ADB 命令封装模块

提供 ADB 文件传输、截图、坐标点击等操作
"""

import subprocess
import os
import time
from pathlib import Path
from typing import Optional, Tuple, List
import logging

logger = logging.getLogger(__name__)


class ADB:
    """ADB 命令封装类"""

    def __init__(self, device_serial: Optional[str] = None):
        """
        初始化 ADB

        Args:
            device_serial: 设备序列号，None 表示默认设备
        """
        self.device_serial = device_serial
        self._adb_prefix = ['adb']
        if device_serial:
            self._adb_prefix.extend(['-s', device_serial])

    def _run(self, args: List[str], timeout: int = 30) -> subprocess.CompletedProcess:
        """
        执行 ADB 命令

        Args:
            args: 命令参数列表
            timeout: 超时秒数

        Returns:
            CompletedProcess 对象
        """
        cmd = self._adb_prefix + args
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return result
        except subprocess.TimeoutExpired:
            logger.error(f"ADB 命令超时: {' '.join(cmd)}")
            raise
        except Exception as e:
            logger.error(f"ADB 命令执行失败: {e}")
            raise

    def shell(self, args: List[str], timeout: int = 30) -> str:
        """
        执行 shell 命令

        Args:
            args: 命令参数
            timeout: 超时秒数

        Returns:
            命令输出
        """
        result = self._run(['shell'] + args, timeout=timeout)
        return result.stdout.strip()

    def devices(self) -> List[Tuple[str, str]]:
        """
        获取设备列表

        Returns:
            [(serial, status), ...]
        """
        result = self._run(['devices'])
        lines = result.stdout.strip().split('\n')[1:]
        devices = []
        for line in lines:
            if line.strip():
                parts = line.split('\t')
                if len(parts) >= 2:
                    devices.append((parts[0], parts[1]))
        return devices

    def pull(self, remote_path: str, local_path: str, timeout: int = 120) -> bool:
        """
        从手机拉取文件

        Args:
            remote_path: 手机上的路径
            local_path: 本地保存路径
            timeout: 超时秒数

        Returns:
            是否成功
        """
        # 确保本地目录存在
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)

        result = self._run(['pull', remote_path, local_path], timeout=timeout)
        return result.returncode == 0

    def push(self, local_path: str, remote_path: str, timeout: int = 120) -> bool:
        """
        推送文件到手机

        Args:
            local_path: 本地文件路径
            remote_path: 手机上的目标路径
            timeout: 超时秒数

        Returns:
            是否成功
        """
        if not os.path.exists(local_path):
            logger.error(f"本地文件不存在: {local_path}")
            return False

        result = self._run(['push', local_path, remote_path], timeout=timeout)
        return result.returncode == 0

    def shell_exists(self, path: str) -> bool:
        """
        检查文件是否存在

        Args:
            path: 手机上的路径

        Returns:
            是否存在
        """
        result = self.shell(['test', '-e', path, '&&', 'echo', '1', '||', 'echo', '0'])
        return '1' in result

    def shell_mkdir(self, path: str) -> bool:
        """
        创建目录

        Args:
            path: 手机上的目录路径

        Returns:
            是否成功
        """
        result = self._run(['shell', 'mkdir', '-p', path])
        return result.returncode == 0

    def shell_ls(self, path: str) -> List[str]:
        """
        列出目录内容

        Args:
            path: 手机上的目录路径

        Returns:
            文件/目录列表
        """
        result = self.shell(['ls', '-la', path])
        if not result:
            return []
        lines = result.split('\n')
        files = []
        for line in lines:
            if line and not line.startswith('d'):
                parts = line.split()
                if len(parts) >= 8:
                    files.append(parts[-1])
        return files

    def screenshot(self, local_path: str) -> bool:
        """
        截图

        Args:
            local_path: 本地保存路径

        Returns:
            是否成功
        """
        # 使用 screencap 截图，然后 pull
        remote_path = '/sdcard/screenshot_tmp.png'

        # 截图
        self.shell(['screencap', '-p', remote_path])

        # 拉取到本地
        success = self.pull(remote_path, local_path)

        # 删除临时文件
        self.shell(['rm', '-f', remote_path])

        return success

    def tap(self, x: int, y: int) -> bool:
        """
        点击坐标

        Args:
            x: X 坐标
            y: Y 坐标

        Returns:
            是否成功
        """
        result = self.shell(['input', 'tap', str(x), str(y)])
        return result == '' or result is None

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 300) -> bool:
        """
        滑动

        Args:
            x1: 起始X
            y1: 起始Y
            x2: 结束X
            y2: 结束Y
            duration: 持续时间（毫秒）

        Returns:
            是否成功
        """
        result = self.shell(['input', 'swipe', str(x1), str(y1), str(x2), str(y2), str(duration)])
        return result == '' or result is None

    def long_press(self, x: int, y: int, duration: int = 1000) -> bool:
        """
        长按

        Args:
            x: X 坐标
            y: Y 坐标
            duration: 持续时间（毫秒）

        Returns:
            是否成功
        """
        return self.swipe(x, y, x, y, duration)

    def press_back(self) -> bool:
        """按返回键"""
        result = self.shell(['input', 'keyevent', 'KEYCODE_BACK'])
        return result == '' or result is None

    def press_home(self) -> bool:
        """按 Home 键"""
        result = self.shell(['input', 'keyevent', 'KEYCODE_HOME'])
        return result == '' or result is None

    def start_app(self, package_name: str) -> bool:
        """
        启动应用

        Args:
            package_name: 包名

        Returns:
            是否成功
        """
        result = self.shell(['monkey', '-p', package_name, '-c', 'android.intent.category.LAUNCHER', '1'])
        return result == '' or result is None

    def current_app(self) -> Tuple[str, str]:
        """
        获取当前应用

        Returns:
            (package, activity)
        """
        result = self.shell(['dumpsys', 'activity', 'activities'])
        lines = result.split('\n')
        for line in lines:
            if 'mResumedActivity' in line or 'mFocusedApp' in line:
                # 解析 package/name
                parts = line.split()
                for part in parts:
                    if '/' in part and 'com.tencent' in part:
                        return part.split('/')[0], part.split('/')[1]
        return ('', '')

    def get_screen_size(self) -> Tuple[int, int]:
        """
        获取屏幕分辨率

        Returns:
            (width, height)
        """
        result = self.shell(['wm', 'size'])
        if 'Physical size:' in result:
            size = result.split('Physical size:')[1].strip()
            parts = size.split('x')
            if len(parts) == 2:
                return int(parts[0]), int(parts[1])
        # 默认值
        return 1440, 3200


def get_default_device() -> Optional[ADB]:
    """
    获取默认设备

    Returns:
        ADB 对象或 None
    """
    adb = ADB()
    devices = adb.devices()
    for serial, status in devices:
        if status == 'device':
            return ADB(serial)
    return None


def tap_ratio(x_ratio: float, y_ratio: float, screen_width: int, screen_height: int) -> Tuple[int, int]:
    """
    将相对坐标转换为绝对坐标

    Args:
        x_ratio: X 比例 (0-1)
        y_ratio: Y 比例 (0-1)
        screen_width: 屏幕宽度
        screen_height: 屏幕高度

    Returns:
        (x, y) 绝对坐标
    """
    x = int(screen_width * x_ratio)
    y = int(screen_height * y_ratio)
    return x, y


def swipe_ratio(x1: float, y1: float, x2: float, y2: float,
                screen_width: int, screen_height: int, duration: int = 300) -> Tuple[int, int, int, int]:
    """
    将相对坐标转换为滑动参数

    Args:
        x1, y1: 起始相对坐标
        x2, y2: 结束相对坐标
        screen_width: 屏幕宽度
        screen_height: 屏幕高度
        duration: 持续时间

    Returns:
        (x1, y1, x2, y2) 绝对坐标
    """
    xi1, yi1 = tap_ratio(x1, y1, screen_width, screen_height)
    xi2, yi2 = tap_ratio(x2, y2, screen_width, screen_height)
    return xi1, yi1, xi2, yi2, duration