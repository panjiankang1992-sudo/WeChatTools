"""
基于 Accessibility Node 的页面状态检测

使用 uiautomator2 的 dump_hierarchy 获取完整 UI 节点信息，
通过 resource-id、text、content-desc 精准定位元素并检测页面状态
"""

import sys
sys.path.insert(0, 'src')

import uiautomator2 as u2
from xml.etree import ElementTree as ET
from typing import List, Dict, Optional, Tuple
import time
import tempfile
import os
import logging

logger = logging.getLogger(__name__)


class ANode:
    """代表一个 UI 节点"""

    def __init__(self, attrib: dict):
        self.attrib = attrib
        self.bounds = attrib.get('bounds', '[0,0][0,0]')
        self.resource_id = attrib.get('resource-id', '')
        self.text = attrib.get('text', '')
        self.content_desc = attrib.get('content-desc', '')
        self.class_name = attrib.get('class', '')
        self.clickable = attrib.get('clickable', 'false') == 'true'
        self.enabled = attrib.get('enabled', 'false') == 'true'

    def __repr__(self):
        return f"ANode(id={self.resource_id.split('/')[-1] if self.resource_id else ''}, text={self.text[:15] if self.text else ''})"

    def center(self) -> Tuple[int, int]:
        """获取节点中心坐标"""
        bounds = self.bounds.replace('[', '').replace(']', ',')
        coords = [int(c) for c in bounds.split(',') if c]
        if len(coords) >= 4:
            x1, y1, x2, y2 = coords[:4]
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return (0, 0)


class NodeFinder:
    """通过 Accessibility Node 信息查找元素"""

    def __init__(self, device: u2.Device = None):
        self.device = device
        self._nodes: List[ANode] = []

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
        return self.device

    def refresh(self) -> 'NodeFinder':
        """刷新节点缓存"""
        if self.device is None:
            self.connect()

        xml = self.device.dump_hierarchy()
        root = ET.fromstring(xml)
        self._nodes = []
        self._parse_node(root, self._nodes)
        return self

    def _parse_node(self, element, nodes: List[ANode]):
        """递归解析节点"""
        attrib = element.attrib
        nodes.append(ANode(attrib))
        for child in element:
            self._parse_node(child, nodes)

    def by_resource_id(self, resource_id: str, exact: bool = False) -> Optional[ANode]:
        """通过 resource-id 查找"""
        for node in self._nodes:
            nid = node.resource_id
            if exact:
                if nid == resource_id:
                    return node
            else:
                # 部分匹配
                if nid.endswith(resource_id) or resource_id in nid:
                    return node
        return None

    def by_text(self, text: str) -> Optional[ANode]:
        """通过 text 精确查找"""
        for node in self._nodes:
            if node.text == text:
                return node
        return None

    def by_text_contains(self, text: str) -> Optional[ANode]:
        """通过 text 模糊查找"""
        for node in self._nodes:
            if text in node.text:
                return node
        return None

    def by_content_desc(self, desc: str) -> Optional[ANode]:
        """通过 content-desc 查找"""
        for node in self._nodes:
            if desc in node.content_desc:
                return node
        return node if node.content_desc == desc else None

    def by_class(self, class_name: str) -> List[ANode]:
        """通过 class 查找"""
        result = []
        for node in self._nodes:
            if class_name in node.class_name:
                result.append(node)
        return result

    def clickable(self) -> List[ANode]:
        """获取所有可点击的节点"""
        return [n for n in self._nodes if n.clickable and n.enabled]

    def click(self, resource_id: str = None, text: str = None,
              content_desc: str = None) -> bool:
        """查找节点并点击"""
        node = None

        if resource_id:
            node = self.by_resource_id(resource_id)
        elif text:
            node = self.by_text(text) or self.by_text_contains(text)
        elif content_desc:
            node = self.by_content_desc(content_desc)

        if not node:
            return False

        x, y = node.center()
        self.device.click(x, y)
        return True

    def dump(self):
        """打印所有节点"""
        print(f"\n=== NodeFinder (共 {len(self._nodes)} 节点) ===")
        for i, node in enumerate(self._nodes):
            print(f"{i}: {node} bounds={node.bounds}")


class AccessibilityDetector:
    """
    基于 Accessibility 的页面状态检测器

    使用 dump_hierarchy 获取 UI 节点，比 OCR 更精准
    """

    # 页面特征定义
    PAGE_FEATURES = {
        'MAIN_HOME': {
            'resource_ids': ['com.tencent.mm:id/tab_on_conf', 'com.tencent.mm:id/tab_me'],
            'texts': ['微信', '通讯录', '发现', '我'],
            'min_match': 3
        },
        'DISCOVER': {
            'resource_ids': ['com.tencent.mm:id/discover_item'],
            'texts': ['发现', '朋友圈', '扫一扫'],
            'min_match': 2
        },
        'MY_MOMENTS': {
            'resource_ids': ['com.tencent.mm:id/my_album'],
            'texts': ['朋友圈', '我的朋友圈'],
            'min_match': 1
        },
        'ALBUM_SELECT': {
            'texts': ['拍摄', '从相册选择', '取消'],
            'min_match': 2
        },
        'POST_EDIT': {
            'resource_ids': ['com.tencent.mm:id/editor', 'com.tencent.mm:id/send_btn'],
            'texts': ['这一刻的想法', '所在位置', '提醒谁看', '发表'],
            'min_match': 1
        },
    }

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.finder = NodeFinder(device)
        self._last_state = None

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
        return self.device

    def detect(self) -> str:
        """
        检测当前页面状态

        Returns:
            页面状态名称，如 'MAIN_HOME', 'DISCOVER' 等
        """
        self.connect()
        self.finder.refresh()

        # 统计匹配
        matched_features = []

        for page_name, features in self.PAGE_FEATURES.items():
            score = 0
            matches = []

            # 检查 resource-id
            if 'resource_ids' in features:
                for rid in features['resource_ids']:
                    node = self.finder.by_resource_id(rid)
                    if node:
                        score += 2
                        matches.append(f"id:{rid}")

            # 检查 text
            if 'texts' in features:
                for text in features['texts']:
                    node = self.finder.by_text_contains(text)
                    if node:
                        score += 1
                        matches.append(f"text:{text}")

            if score >= features['min_match']:
                matched_features.append((page_name, score, matches))

        # 返回得分最高的
        if matched_features:
            matched_features.sort(key=lambda x: x[1], reverse=True)
            best = matched_features[0]
            state = best[0]
            logger.debug(f"页面检测: {state} (score={best[1]}, matches={best[2]})")
            self._last_state = state
            return state

        # 默认返回 UNKNOWN
        logger.debug(f"页面检测: UNKNOWN (nodes={len(self.finder._nodes)})")
        return 'UNKNOWN'

    def dump_nodes(self):
        """打印当前页面节点"""
        self.finder.dump()


def test_detector():
    """测试检测器"""
    print("=== 测试 AccessibilityDetector ===")

    detector = AccessibilityDetector()
    detector.connect()

    while True:
        state = detector.detect()
        print(f"\n当前页面: {state}")

        cmd = input("按回车刷新，q退出: ")
        if cmd == 'q':
            break


if __name__ == '__main__':
    test_detector()