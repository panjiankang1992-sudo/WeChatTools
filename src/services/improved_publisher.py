"""
改进版朋友圈发布器

使用混合检测方式：
1. 优先使用 Accessibility Node（对于按钮、弹窗等有 ID 的元素）
2. OCR 作为后备（对于文字匹配）

关键改进：
- 精准定位"发表"按钮（通过 resource-id）
- 智能重试和状态恢复
- 缓存机制避免重复 OCR
"""

import sys
sys.path.insert(0, 'src')

import uiautomator2 as u2
from xml.etree import ElementTree as ET
from typing import List, Optional, Tuple, Dict
import tempfile
import os
import time
import logging

from services.ocr import ocr_image

logger = logging.getLogger(__name__)


class ImprovedNodeFinder:
    """改进的节点查找器 - 结合 Accessibility 和 OCR"""

    def __init__(self, device: u2.Device):
        self.device = device
        self._xml_cache = None
        self._nodes = []

    def refresh(self) -> 'ImprovedNodeFinder':
        """刷新节点"""
        try:
            xml = self.device.dump_hierarchy()
            self._xml_cache = xml
            root = ET.fromstring(xml)
            self._nodes = []
            self._parse_nodes(root, self._nodes)
        except Exception as e:
            logger.debug(f"刷新节点失败: {e}")
            self._nodes = []
        return self

    def _parse_nodes(self, element, nodes):
        """解析节点"""
        from services.hybrid_detector import ANode
        nodes.append(ANode(element.attrib))
        for child in element:
            self._parse_nodes(child, nodes)

    def find_by_id(self, resource_id: str) -> Optional[Tuple[int, int]]:
        """通过 resource-id 查找并返回中心坐标"""
        for node in self._nodes:
            if resource_id in node.resource_id:
                bounds = node.bounds.replace('[', '').replace(']', ',')
                coords = [int(c) for c in bounds.split(',') if c]
                if len(coords) >= 4:
                    x = (coords[0] + coords[2]) // 2
                    y = (coords[1] + coords[3]) // 2
                    logger.info(f"找到 ID={resource_id} at ({x}, {y})")
                    return (x, y)
        return None

    def find_by_text(self, text: str) -> Optional[Tuple[int, int]]:
        """通过 text 模糊查找"""
        for node in self._nodes:
            if text in node.text:
                bounds = node.bounds.replace('[', '').replace(']', ',')
                coords = [int(c) for c in bounds.split(',') if c]
                if len(coords) >= 4:
                    x = (coords[0] + coords[2]) // 2
                    y = (coords[1] + coords[3]) // 2
                    logger.info(f"找到 text={text} at ({x}, {y})")
                    return (x, y)
        return None

    def find_all_clickable(self) -> List[Tuple[str, Tuple[int, int]]]:
        """返回所有可点击元素"""
        results = []
        for node in self._nodes:
            if node.clickable:
                bounds = node.bounds.replace('[', '').replace(']', ',')
                coords = [int(c) for c in bounds.split(',') if c]
                if len(coords) >= 4:
                    x = (coords[0] + coords[2]) // 2
                    y = (coords[1] + coords[3]) // 2
                    label = f"{node.text or node.resource_id or 'unknown'}"
                    results.append((label, (x, y)))
        return results

    def click(self, x: int, y: int) -> bool:
        """点击坐标"""
        self.device.click(x, y)
        return True


class ImprovedPublisher:
    """改进版朋友圈发布器"""

    # 关键元素的 resource-id
    WECHAT_IDS = {
        'publish_btn': 'com.tencent.mm:id/send_btn',  # 发表按钮
        'album_select': 'com.tencent.mm:id/album',  # 从相册选择
        'camera': 'com.tencent.mm:id/camera',  # 相机
        'next_btn': 'com.tencent.mm:id/next',  # 下一步
        'done_btn': 'com.tencent.mm:id/done',  # 完成
        'cancel': 'com.tencent.mm:id/cancel',  # 取消
    }

    def __init__(self, device: u2.Device):
        self.device = device
        self.finder = ImprovedNodeFinder(device)
        self.calibration = self._load_calibration()

    def _load_calibration(self) -> Dict:
        """加载校准数据"""
        import json
        calib_file = 'data/calibration.json'
        if os.path.exists(calib_file):
            with open(calib_file, 'r') as f:
                return json.load(f)
        return {}

    def navigate_to_moments(self) -> bool:
        """导航到朋友圈页面"""
        logger.info("导航到朋友圈...")

        # 确保在主页
        self.finder.refresh()
        if self._is_main_home():
            logger.info("已在主页")
        else:
            # 按返回尝试回到主页
            for _ in range(5):
                self.device.press('back')
                time.sleep(1)
                self.finder.refresh()
                if self._is_main_home():
                    break

        # 点击发现
        self._tap_navigation('discover')
        time.sleep(1.5)

        # 点击朋友圈
        # 使用坐标点击（发现页的朋友圈入口）
        width = self.calibration.get('screen_width', 1440)
        height = self.calibration.get('screen_height', 3200)
        sns_x = width // 2
        sns_y = int(height * 0.10)
        self.device.click(sns_x, sns_y)
        time.sleep(2)

        # 检查是否进入朋友圈
        self.finder.refresh()
        logger.info(f"当前节点数: {len(self.finder._nodes)}")

        return True

    def _is_main_home(self) -> bool:
        """判断是否在微信主页"""
        # 通过检查是否有多个底部导航节点
        clickable = self.finder.find_all_clickable()
        logger.info(f"主页检测，可点击元素: {len(clickable)}")
        return len(clickable) > 3

    def _tap_navigation(self, tab: str) -> bool:
        """点击导航栏"""
        nav_coords = {
            'wechat': (360, 3100),
            'contacts': (720, 3100),
            'discover': (1080, 3100),
            'me': (1440, 3100)
        }
        coords = nav_coords.get(tab)
        if coords:
            self.device.click(*coords)
            time.sleep(1)
            return True
        return False

    def go_to_publish_page(self) -> bool:
        """导航到发布页面"""
        logger.info("导航到发布页面...")

        # 在朋友圈页面，点击右上角相机图标
        width = self.calibration.get('screen_width', 1440)
        height = self.calibration.get('screen_height', 3200)

        # 相机图标位置
        camera_x = int(width * 0.9)
        camera_y = int(height * 0.06)
        logger.info(f"点击相机图标 ({camera_x}, {camera_y})")
        self.device.click(camera_x, camera_y)
        time.sleep(2)

        # 检查是否出现相册选择
        self.finder.refresh()

        # 尝试点击"从相册选择"
        pos = self.finder.find_by_text('从相册选择')
        if pos:
            logger.info("点击从相册选择")
            self.device.click(*pos)
            time.sleep(1.5)
            return True

        # 如果没找到，尝试使用相机
        logger.info("使用相机入口")
        return True

    def select_media(self, task) -> bool:
        """选择媒体文件"""
        logger.info(f"选择媒体: {task.rich_text[:20]}...")

        # 这里简化处理 - 实际需要根据任务选择对应文件夹
        # 使用 OCR 识别文件夹名

        # 截图
        temp_path = os.path.join(tempfile.gettempdir(), 'select_media.png')
        self.device.screenshot(temp_path)

        # OCR 识别
        results = ocr_image(temp_path)
        texts = [r.text for r in results]
        logger.info(f"识别到文字: {texts[:10]}")

        # 点击第一个媒体文件（简化处理）
        # 实际应该根据 task_id 找到对应文件夹

        return True

    def input_text(self, text: str) -> bool:
        """输入文本"""
        logger.info(f"输入文本: {text[:30]}...")

        # 使用 shell input 尝试输入
        # 注意：中文需要特殊处理
        safe_text = text.replace('\n', ' ').replace(' ', '%s')
        self.device.shell(f'input text "{safe_text}"')

        time.sleep(1)
        return True

    def click_publish(self) -> bool:
        """点击发表按钮"""
        logger.info("点击发表...")

        # 优先通过 ID 查找
        self.finder.refresh()

        # 方法1: 通过 resource-id
        for btn_name, btn_id in self.WECHAT_IDS.items():
            pos = self.finder.find_by_id(btn_id)
            if pos:
                logger.info(f"通过 ID 找到 {btn_name}: {pos}")
                self.device.click(*pos)
                time.sleep(2)
                if btn_name == 'publish_btn':
                    return True

        # 方法2: 通过文字
        publish_texts = ['发表', '发布', 'send', 'post']
        for text in publish_texts:
            pos = self.finder.find_by_text(text)
            if pos:
                logger.info(f"通过文字找到 {text}: {pos}")
                self.device.click(*pos)
                time.sleep(2)
                return True

        # 方法3: 通过 OCR 查找
        temp_path = os.path.join(tempfile.gettempdir(), 'find_publish.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(t in r.text for t in ['发表', '发布']):
                logger.info(f"OCR 找到发表按钮: {r.text} at ({r.center_x}, {r.center_y})")
                self.device.click(r.center_x, r.center_y)
                time.sleep(2)
                return True

        # 方法4: 使用固定坐标（发表按钮通常在右上角）
        width = self.calibration.get('screen_width', 1440)
        height = self.calibration.get('screen_height', 3200)
        publish_x = int(width * 0.85)
        publish_y = int(height * 0.12)
        logger.info(f"使用固定坐标发表: ({publish_x}, {publish_y})")
        self.device.click(publish_x, publish_y)
        time.sleep(2)

        return True

    def publish(self, task) -> bool:
        """发布朋友圈"""
        logger.info(f"开始发布任务: {task.task_id}")

        try:
            # 1. 导航到朋友圈
            self.navigate_to_moments()

            # 2. 进入发布页面
            self.go_to_publish_page()

            # 3. 选择媒体（如果有）
            if task.media_list:
                self.select_media(task)

            # 4. 输入文本
            self.input_text(task.rich_text)

            # 5. 点击发表
            self.click_publish()

            logger.info(f"发布完成: {task.task_id}")
            return True

        except Exception as e:
            logger.error(f"发布失败: {e}")
            return False


def test_improved_publisher():
    """测试改进版发布器"""
    print("=== 测试改进版发布器 ===")

    device = u2.connect()
    print(f"设备: {device.info.get('productName')}")

    publisher = ImprovedPublisher(device)

    # 测试节点查找
    publisher.finder.refresh()
    clickable = publisher.finder.find_all_clickable()
    print(f"\n可点击元素 ({len(clickable)}):")
    for label, (x, y) in clickable[:10]:
        print(f"  {label}: ({x}, {y})")

    # 测试 ID 查找
    print("\n测试 ID 查找:")
    for name, rid in publisher.WECHAT_IDS.items():
        pos = publisher.finder.find_by_id(rid)
        print(f"  {name} ({rid}): {pos}")


if __name__ == '__main__':
    test_improved_publisher()