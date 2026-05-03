"""
基于 Accessibility Node 的定位和点击

利用 uiautomator2 的 dump_hierarchy 获取完整 UI 节点信息，
通过 resource-id、text、content-desc 精准定位元素
"""

import sys
sys.path.insert(0, 'src')

import uiautomator2 as u2
from xml.etree import ElementTree as ET
from typing import List, Dict, Optional, Tuple
import time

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
        return f"ANode(id={self.resource_id}, text={self.text[:20]}, desc={self.content_desc[:20]})"

    def center(self) -> Tuple[int, int]:
        """获取节点中心坐标"""
        # 解析 bounds "[x1,y1][x2,y2]"
        bounds = self.bounds.replace('[', '').replace(']', ',')
        coords = [int(c) for c in bounds.split(',') if c]
        if len(coords) >= 4:
            x1, y1, x2, y2 = coords[:4]
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return (0, 0)


class NodeFinder:
    """通过 Accessibility Node 信息查找元素"""

    def __init__(self, device: u2.Device):
        self.device = device
        self._xml_cache = None
        self._nodes = []

    def refresh(self) -> 'NodeFinder':
        """刷新节点缓存"""
        xml = self.device.dump_hierarchy()
        self._xml_cache = xml

        # 解析 XML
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

    def by_resource_id(self, resource_id: str) -> Optional[ANode]:
        """通过 resource-id 查找"""
        # 简化匹配：支持部分匹配
        for node in self._nodes:
            if resource_id in node.resource_id or node.resource_id.endswith(resource_id):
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
        return None

    def by_class(self, class_name: str) -> List[ANode]:
        """通过 class 查找（返回所有匹配的）"""
        result = []
        for node in self._nodes:
            if class_name in node.class_name:
                result.append(node)
        return result

    def clickable(self) -> List[ANode]:
        """获取所有可点击的节点"""
        return [n for n in self._nodes if n.clickable and n.enabled]

    def dump(self, filter_text: str = None):
        """打印所有节点（用于调试）"""
        print(f"\n=== NodeFinder Dump (共 {len(self._nodes)} 节点) ===")
        for i, node in enumerate(self._nodes):
            if filter_text and filter_text not in str(node):
                continue
            print(f"{i}: {node} bounds={node.bounds}")

    def find_and_click(self, resource_id: str = None, text: str = None,
                       content_desc: str = None) -> bool:
        """
        查找节点并点击

        Args:
            resource_id: resource-id (支持部分匹配)
            text: 文字
            content_desc: content-desc

        Returns:
            是否成功
        """
        node = None

        if resource_id:
            node = self.by_resource_id(resource_id)
        elif text:
            node = self.by_text(text) or self.by_text_contains(text)
        elif content_desc:
            node = self.by_content_desc(content_desc)

        if not node:
            print(f"未找到节点: resource_id={resource_id}, text={text}, content_desc={content_desc}")
            return False

        x, y = node.center()
        print(f"点击 {node} at ({x}, {y})")
        self.device.click(x, y)
        return True


def test_node_finder():
    """测试 NodeFinder"""
    print("=== 测试 NodeFinder ===")

    device = u2.connect()
    print(f"设备: {device.info.get('productName')}")

    # 刷新节点
    finder = NodeFinder(device)
    finder.refresh()

    # 打印所有节点
    finder.dump()

    return finder


def test_find_wechat_elements():
    """查找微信特定元素"""
    print("\n=== 查找微信元素 ===")

    device = u2.connect()
    finder = NodeFinder(device)
    finder.refresh()

    # 查找按钮
    print("\n可点击的节点:")
    for node in finder.clickable()[:10]:
        print(f"  {node}")

    # 查找特定 resource-id
    print("\n查找 '确定' 按钮:")
    btn = finder.by_text("确定")
    if btn:
        print(f"找到: {btn}")
        x, y = btn.center()
        print(f"中心坐标: ({x}, {y})")
    else:
        print("未找到")

    # 查找特定 resource-id
    print("\n查找 mm_alert_ok_btn:")
    btn = finder.by_resource_id("mm_alert_ok_btn")
    if btn:
        print(f"找到: {btn}")
        x, y = btn.center()
        print(f"中心坐标: ({x}, {y})")
    else:
        print("未找到")

    return finder


def test_click_button():
    """测试点击按钮"""
    print("\n=== 测试点击按钮 ===")

    device = u2.connect()
    finder = NodeFinder(device)
    finder.refresh()

    # 查找并点击"确定"按钮
    if finder.find_and_click(text="确定"):
        print("点击成功")
        time.sleep(1)
    else:
        print("点击失败")


if __name__ == '__main__':
    # 测试基本功能
    finder = test_node_finder()

    # 查找微信元素
    test_find_wechat_elements()

    # 测试点击
    # test_click_button()