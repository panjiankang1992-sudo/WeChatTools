"""
节点位置缓存 - 智能识别固定UI元素位置

固定元素（初始化一次，长期有效）：
- 导航栏：微信、通讯录、发现、我
- 朋友圈入口
- 发布按钮（发表/发布）
- 各种固定图标和按钮

动态元素（每次需要检测）：
- 图片/视频列表
- 具体的选择项
"""

import os
import json
import time
import uiautomator2 as u2
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import logging

from services.ocr import ocr_image

logger = logging.getLogger(__name__)


@dataclass
class NodePosition:
    """节点位置"""
    name: str  # 元素名称
    x: int  # 中心X
    y: int  # 中心Y
    width: int = 0
    height: int = 0
    confidence: float = 0.0  # OCR 置信度
    source: str = "cache"  # cache, ocr, manual
    page: str = "unknown"  # 元素所属页面


class NodeCache:
    """
    节点位置缓存管理器

    功能：
    1. 自动检测并缓存固定UI元素位置
    2. 存储到本地文件
    3. 加载缓存加快操作
    """

    # 缓存文件路径
    CACHE_FILE = 'data/node_cache.json'

    # 初始化时需要识别的固定元素 - 按页面分组
    # 注意：'朋友圈' 在不同页面代表不同元素
    INIT_ELEMENTS = {
        # 导航栏（所有页面通用）
        'nav_wechat': ['微信'],
        'nav_contacts': ['通讯录'],
        'nav_discover': ['发现'],
        'nav_me': ['我'],

        # 发现页的元素
        'discover_sns_entry': ['朋友圈'],  # 发现页的朋友圈入口
        'discover_video': ['视频号'],
        'discover_live': ['直播'],
        'discover_scan': ['扫一扫'],
        'discover_search': ['搜一搜'],
        'discover_nearby': ['附近的人'],
        'discover_miniapp': ['小程序'],

        # 我页面的元素
        'me_sns_entry': ['朋友圈'],  # 我页面或个人主页的朋友圈入口
        'me_pay': ['支付'],
        'me_favorites': ['收藏'],
        'me_gallery': ['相册'],
        'me_card': ['卡包'],
        'me_profile': ['百事通'],  # 个人主页标志

        # 朋友圈页面的元素
        'sns_publish_camera': ['相机'],  # 朋友圈页右上角相机图标

        # 发布页的元素
        'publish_album': ['从相册选择'],
        'publish_send': ['发表', '发布'],
        'confirm': ['确定', '是'],
        'cancel': ['取消', '否'],
    }

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.nodes: Dict[str, NodePosition] = {}
        self._initialized = False

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
        return self.device

    def load(self) -> bool:
        """加载缓存"""
        if not os.path.exists(self.CACHE_FILE):
            logger.info("缓存文件不存在")
            return False

        try:
            with open(self.CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.nodes = {}
            for name, node_data in data.items():
                self.nodes[name] = NodePosition(**node_data)

            logger.info(f"加载缓存: {len(self.nodes)} 个节点")
            self._initialized = True
            return True

        except Exception as e:
            logger.warning(f"加载缓存失败: {e}")
            return False

    def save(self):
        """保存缓存"""
        os.makedirs(os.path.dirname(self.CACHE_FILE), exist_ok=True)

        try:
            data = {name: asdict(pos) for name, pos in self.nodes.items()}
            with open(self.CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"保存缓存: {len(self.nodes)} 个节点")
            return True

        except Exception as e:
            logger.error(f"保存缓存失败: {e}")
            return False

    def get(self, name: str) -> Optional[Tuple[int, int]]:
        """获取节点位置"""
        node = self.nodes.get(name)
        if node:
            return (node.x, node.y)
        return None

    def set(self, name: str, x: int, y: int, confidence: float = 1.0,
            source: str = "ocr", page: str = "unknown"):
        """设置节点位置"""
        self.nodes[name] = NodePosition(
            name=name,
            x=x,
            y=y,
            confidence=confidence,
            source=source,
            page=page
        )

    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        # 核心导航栏必须有
        required_nav = ['nav_wechat', 'nav_contacts', 'nav_discover', 'nav_me']
        has_nav = all(name in self.nodes for name in required_nav)

        # 发现页的朋友圈入口
        has_sns = 'discover_sns_entry' in self.nodes

        return has_nav and has_sns

    def initialize(self, page: str = 'main') -> bool:
        """
        初始化节点缓存

        Args:
            page: 要初始化的页面 ('main', 'discover', 'sns', 'publish', 'me')
        """
        self.connect()
        logger.info(f"开始初始化节点缓存: {page}")

        # 根据页面确定在哪个页面截图
        if page == 'main' or page == 'discover':
            self._navigate_to_main()
        elif page == 'me':
            self._navigate_to_me()
        elif page == 'sns':
            self._navigate_to_sns()
        elif page == 'publish':
            self._navigate_to_publish()

        time.sleep(1)

        # 截图
        temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_init.png')
        self.device.screenshot(temp_path)

        # OCR 识别
        results = ocr_image(temp_path)
        logger.info(f"OCR 识别到 {len(results)} 个元素")

        # 获取屏幕高度用于判断
        height = self.device.info.get('displayHeight', 3200)

        # 追踪哪些"朋友圈"已经被设置
        sns_entries_set = {'discover': False, 'me': False}

        # 匹配固定元素
        for name, keywords in self.INIT_ELEMENTS.items():
            # 跳过已缓存的元素
            if name in self.nodes and self.nodes[name].source == 'cache':
                continue

            for r in results:
                for kw in keywords:
                    if kw.lower() in r.text.lower():
                        # 特殊情况："朋友圈" 需要根据 Y 坐标和当前页面判断
                        if '朋友圈' in r.text:
                            if r.center_y > height * 0.9:
                                # 底部导航栏的"朋友圈" -> 跳过
                                break
                            elif page == 'me':
                                # 我页面 -> 设置为 me_sns_entry
                                if not sns_entries_set['me']:
                                    self.set('me_sns_entry', r.center_x, r.center_y, r.confidence, 'ocr', 'content')
                                    sns_entries_set['me'] = True
                                    break
                            else:
                                # 发现页/主页 -> 设置为 discover_sns_entry
                                if not sns_entries_set['discover']:
                                    self.set('discover_sns_entry', r.center_x, r.center_y, r.confidence, 'ocr', 'content')
                                    sns_entries_set['discover'] = True
                                    break
                        else:
                            # 其他元素正常处理
                            elem_page = self._get_page_by_y(r.center_y)
                            self.set(name, r.center_x, r.center_y, r.confidence, 'ocr', elem_page)
                            break

        # 保存缓存
        self.save()
        self._initialized = True

        logger.info(f"初始化完成: {len(self.nodes)} 个节点")
        return self.is_initialized()

    def _get_page_by_y(self, y: int) -> str:
        """根据 Y 坐标判断元素所属页面"""
        height = self.device.info.get('displayHeight', 3200) if self.device else 3200

        # 底部导航栏 (最后 10%)
        if y > height * 0.9:
            return 'nav'
        # 中间区域
        elif y > height * 0.2:
            return 'content'
        # 顶部区域
        else:
            return 'header'

    def _navigate_to_main(self):
        """导航到微信主页（显示发现页内容）"""
        # 启动微信
        pkg = self.device.info.get('currentPackageName')
        if pkg != 'com.tencent.mm':
            self.device.app_start('com.tencent.mm')
            time.sleep(2)

        # 按返回键直到在主页
        for i in range(5):
            temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_nav.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)

            # 检查是否有发现页特有的内容（如视频号）
            # 发现页有视频号/直播等，"我"页面没有
            has_video = any('视频号' in r.text or '直播' in r.text for r in results)
            has_discover_related = has_video

            # 也检查朋友圈位置 - 发现页的朋友圈在顶部附近（Y < 800）
            has_sns_near_top = any('朋友圈' in r.text and r.center_y < 800 for r in results)

            if has_discover_related and has_sns_near_top:
                # 已经在发现页
                logger.info("已在发现页")
                return

            # 检查是否在微信内的某个页面
            in_wechat = any(r.text == '发现' and r.center_y > 3000 for r in results)
            if in_wechat:
                # 点击发现 tab
                for r in results:
                    if r.text == '发现' and r.center_y > 3000:
                        self.device.click(r.center_x, r.center_y)
                        time.sleep(1)
                        break
                return

            # 不在微信，按返回
            self.device.press('back')
            time.sleep(0.5)

    def _navigate_to_me(self):
        """导航到我页面"""
        self._navigate_to_main()
        time.sleep(0.5)

        # 点击"我" tab
        pos = self.get('nav_me')
        if pos:
            self.device.click(*pos)
        else:
            temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_nav.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            for r in results:
                if r.text == '我' and r.center_y > 3000:
                    self.device.click(r.center_x, r.center_y)
                    break
        time.sleep(1.5)

    def _navigate_to_discover(self):
        """导航到发现页"""
        self._navigate_to_main()
        time.sleep(0.5)

        # 点击发现 tab
        pos = self.get('nav_discover')
        if pos:
            self.device.click(*pos)
        else:
            temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_nav.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            for r in results:
                if r.text == '发现' and r.center_y > 3000:
                    self.device.click(r.center_x, r.center_y)
                    break
        time.sleep(1.5)

    def _navigate_to_sns(self):
        """导航到朋友圈"""
        self._navigate_to_discover()
        time.sleep(0.5)

        # 点击发现页的朋友圈入口
        pos = self.get('discover_sns_entry')
        if pos:
            self.device.click(*pos)
        else:
            temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_nav.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            for r in results:
                # 发现页的朋友圈在中间区域 (Y < 2000)
                if '朋友圈' in r.text and r.center_y < 2000:
                    self.device.click(r.center_x, r.center_y)
                    break
        time.sleep(2)

    def _navigate_to_publish(self):
        """导航到发布页"""
        self._navigate_to_sns()
        time.sleep(0.5)

        # 点击右上角相机图标
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)

        camera_x = int(width * 0.88)
        camera_y = int(height * 0.05)
        self.device.click(camera_x, camera_y)
        time.sleep(2)

    def click(self, name: str) -> bool:
        """点击缓存的节点"""
        pos = self.get(name)
        if pos:
            x, y = pos
            self.device.click(x, y)
            logger.info(f"点击 {name}: ({x}, {y})")
            return True
        logger.warning(f"节点不存在: {name}")
        return False

    def dump(self):
        """打印所有缓存节点"""
        print(f"\n=== NodeCache ({len(self.nodes)} nodes) ===")
        # 按页面分组显示
        by_page = {}
        for name, node in self.nodes.items():
            page = node.page if node.page else 'unknown'
            if page not in by_page:
                by_page[page] = []
            by_page[page].append(f"  {name}: ({node.x}, {node.y}) [{node.source}]")

        for page, nodes in sorted(by_page.items()):
            print(f"\n[{page}]")
            for n in nodes:
                print(n)


class SmartNavigator:
    """
    智能导航器 - 使用缓存加快操作
    """

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.cache = NodeCache(device)
        self._cache_loaded = False

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
        self.cache.device = self.device
        return self.device

    def ensure_cache(self) -> bool:
        """确保缓存可用"""
        if not self._cache_loaded:
            self.cache.load()
            self._cache_loaded = True

        if not self.cache.is_initialized():
            logger.info("缓存未初始化，开始初始化...")
            # 尝试多次初始化
            for attempt in range(3):
                if self.cache.initialize():
                    break
                time.sleep(1)

        return self.cache.is_initialized()

    def navigate_to_sns(self) -> bool:
        """导航到朋友圈"""
        self.connect()

        # 尝试使用缓存
        if self.ensure_cache():
            logger.info("使用缓存导航到朋友圈")

            # 点击发现 tab
            if self.cache.click('nav_discover'):
                time.sleep(1.5)

            # 点击发现页的朋友圈入口
            if self.cache.click('discover_sns_entry'):
                time.sleep(2)
                return True

        # 兜底：OCR 识别
        logger.info("缓存未命中，使用 OCR 导航")
        return self._ocr_navigate_to_sns()

    def _ocr_navigate_to_sns(self) -> bool:
        """OCR 导航到朋友圈（兜底方案）"""
        temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_nav.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)
        texts = [r.text for r in results]

        logger.info(f"当前界面: {texts[:10]}")

        # 查找发现
        for r in results:
            if '发现' in r.text:
                self.device.click(r.center_x, r.center_y)
                time.sleep(1.5)
                break

        # 重新截图找朋友圈
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if '朋友圈' in r.text:
                self.device.click(r.center_x, r.center_y)
                time.sleep(2)
                return True

        return False

    def click_publish(self) -> bool:
        """点击发表按钮"""
        self.connect()

        if self.ensure_cache():
            if self.cache.click('publish_send'):
                return True

        # OCR 兜底
        return self._ocr_click_publish()

    def _ocr_click_publish(self) -> bool:
        """OCR 点击发表（兜底方案）"""
        temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_publish.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['发表', '发布']):
                self.device.click(r.center_x, r.center_y)
                logger.info(f"OCR 点击发表: {r.text}")
                return True

        return False

    def confirm(self) -> bool:
        """点击确定"""
        self.connect()

        if self.ensure_cache():
            if self.cache.click('confirm'):
                return True

        # OCR 兜底
        temp_path = os.path.join(os.path.dirname(__file__), '..', '..', 'temp_confirm.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['确定', '是', 'ok']):
                self.device.click(r.center_x, r.center_y)
                return True

        return False


def test_node_cache():
    """测试节点缓存"""
    print('=== 测试节点缓存 ===')

    navigator = SmartNavigator()
    navigator.connect()

    # 测试加载/初始化
    print("\n1. 检查缓存...")
    if navigator.ensure_cache():
        print("   缓存有效")
        navigator.cache.dump()
    else:
        print("   缓存无效，需要初始化")

    # 测试 OCR 兜底
    print("\n2. OCR 导航测试...")
    navigator._ocr_navigate_to_sns()


if __name__ == '__main__':
    test_node_cache()