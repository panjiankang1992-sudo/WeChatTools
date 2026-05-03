"""
混合检测器 - 节点优先，OCR兜底

检测优先级:
1. resource-id 精确匹配 (最快最准)
2. text/content-desc 模糊匹配
3. OCR 文字识别 (兜底)
"""

import uiautomator2 as u2
from xml.etree import ElementTree as ET
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict, Any
import os
import tempfile
import time
import logging

logger = logging.getLogger(__name__)


@dataclass
class DetectedElement:
    """检测到的元素"""
    text: str
    bounds: Tuple[int, int, int, int]  # x1, y1, x2, y2
    center: Tuple[int, int]
    confidence: float = 1.0
    source: str = "node"  # node, ocr


class NodeDetector:
    """基于 Accessibility Node 的检测器"""

    def __init__(self, device: u2.Device):
        self.device = device
        self._xml_cache = None
        self._root = None

    def refresh(self, compressed: bool = True) -> 'NodeDetector':
        """刷新节点树"""
        try:
            self._xml_cache = self.device.dump_hierarchy(compressed=compressed)
            self._root = ET.fromstring(self._xml_cache)
        except Exception as e:
            logger.debug(f"刷新节点失败: {e}")
            self._root = None
        return self

    def find_by_id(self, resource_id: str) -> Optional[DetectedElement]:
        """通过 resource-id 查找 (精确匹配 resourceId)"""
        if not self._root:
            return None

        for elem in self._root.iter():
            rid = elem.get('resourceId', '')
            if rid == resource_id:
                bounds = self._parse_bounds(elem.get('bounds', ''))
                if bounds:
                    return DetectedElement(
                        text=elem.get('text', '') or elem.get('content-desc', ''),
                        bounds=bounds,
                        center=self._bounds_center(bounds),
                        source='node'
                    )
        return None

    def find_by_id_contains(self, partial_id: str) -> Optional[DetectedElement]:
        """通过 resource-id 部分匹配"""
        if not self._root:
            return None

        for elem in self._root.iter():
            rid = elem.get('resourceId', '')
            if partial_id in rid:
                bounds = self._parse_bounds(elem.get('bounds', ''))
                if bounds:
                    return DetectedElement(
                        text=elem.get('text', '') or '',
                        bounds=bounds,
                        center=self._bounds_center(bounds),
                        source='node'
                    )
        return None

    def find_by_text(self, text: str, exact: bool = False) -> Optional[DetectedElement]:
        """通过 text 查找"""
        if not self._root:
            return None

        for elem in self._root.iter():
            t = elem.get('text', '') or elem.get('content-desc', '')
            if exact:
                if t == text:
                    bounds = self._parse_bounds(elem.get('bounds', ''))
                    if bounds:
                        return DetectedElement(
                            text=t,
                            bounds=bounds,
                            center=self._bounds_center(bounds),
                            source='node'
                        )
            else:
                if text in t:
                    bounds = self._parse_bounds(elem.get('bounds', ''))
                    if bounds:
                        return DetectedElement(
                            text=t,
                            bounds=bounds,
                            center=self._bounds_center(bounds),
                            source='node'
                        )
        return None

    def find_all_clickable(self) -> List[DetectedElement]:
        """返回所有可点击元素"""
        results = []
        if not self._root:
            return results

        for elem in self._root.iter():
            clickable = elem.get('clickable', 'false')
            if clickable == 'true':
                bounds = self._parse_bounds(elem.get('bounds', ''))
                if bounds:
                    results.append(DetectedElement(
                        text=elem.get('text', '') or elem.get('content-desc', '') or '',
                        bounds=bounds,
                        center=self._bounds_center(bounds),
                        source='node'
                    ))
        return results

    def find_by_keyword(self, keyword: str) -> Optional[DetectedElement]:
        """通过关键词查找 (匹配 text 或 content-desc)"""
        if not self._root:
            return None

        keyword_lower = keyword.lower()
        for elem in self._root.iter():
            t = elem.get('text', '') or elem.get('content-desc', '') or ''
            if keyword_lower in t.lower():
                bounds = self._parse_bounds(elem.get('bounds', ''))
                if bounds:
                    return DetectedElement(
                        text=t,
                        bounds=bounds,
                        center=self._bounds_center(bounds),
                        source='node'
                    )
        return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int, int, int]]:
        """解析 bounds 字符串"""
        if not bounds_str:
            return None
        try:
            parts = bounds_str.replace('[', '').replace(']', ',').split(',')
            if len(parts) >= 4:
                return (int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]))
        except:
            pass
        return None

    def _bounds_center(self, bounds: Tuple[int, int, int, int]) -> Tuple[int, int]:
        """计算边界中心点"""
        return ((bounds[0] + bounds[2]) // 2, (bounds[1] + bounds[3]) // 2)


class OCRDetector:
    """基于 OCR 的检测器"""

    def __init__(self):
        self._reader = None

    def _get_reader(self):
        """懒加载 RapidOCR"""
        if self._reader is None:
            from services.ocr import _get_rapid_reader
            self._reader = _get_rapid_reader()
        return self._reader

    def find_text(self, device: u2.Device, text: str, exact: bool = False) -> Optional[DetectedElement]:
        """在截图上查找文字"""
        from services.ocr import ocr_image

        temp_path = os.path.join(tempfile.gettempdir(), 'ocr_detect.png')
        device.screenshot(temp_path)

        results = ocr_image(temp_path)

        text_lower = text.lower()
        for r in results:
            if exact:
                if r.text == text:
                    return DetectedElement(
                        text=r.text,
                        bounds=r.bounds,
                        center=(r.center_x, r.center_y),
                        confidence=r.confidence,
                        source='ocr'
                    )
            else:
                if text_lower in r.text.lower():
                    return DetectedElement(
                        text=r.text,
                        bounds=r.bounds,
                        center=(r.center_x, r.center_y),
                        confidence=r.confidence,
                        source='ocr'
                    )
        return None

    def find_all_texts(self, device: u2.Device, keywords: List[str]) -> List[DetectedElement]:
        """查找多个关键词"""
        from services.ocr import ocr_image

        temp_path = os.path.join(tempfile.gettempdir(), 'ocr_detect.png')
        device.screenshot(temp_path)

        results = ocr_image(temp_path)

        found = []
        keywords_lower = [k.lower() for k in keywords]

        for r in results:
            for kw in keywords_lower:
                if kw in r.text.lower():
                    found.append(DetectedElement(
                        text=r.text,
                        bounds=r.bounds,
                        center=(r.center_x, r.center_y),
                        confidence=r.confidence,
                        source='ocr'
                    ))
                    break
        return found


class HybridDetector:
    """
    混合检测器 - 结合 NodeDetector 和 OCRDetector

    使用策略:
    1. 先尝试 NodeDetector (快，准)
    2. Node 找不到再用 OCRDetector (慢，兜底)
    """

    # 页面特征
    PAGE_SIGNATURES = {
        'MAIN_HOME': {
            'keywords': ['微信(', '微信)', '通讯录', '发现', '我'],
            'min_match': 3,
        },
        'DISCOVER': {
            'keywords': ['发现', '朋友圈'],
            'min_match': 1,
        },
        'CHAT_LIST': {
            'keywords': ['微信', '聊天'],
            'min_match': 1,
        },
        'PUBLISH_EDITOR': {
            'keywords': ['这一刻的想法', '所在位置', '提醒谁看', '发表'],
            'min_match': 2,
        }
    }

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.node = NodeDetector(device) if device else None
        self.ocr = OCRDetector()

    def connect(self):
        """连接设备"""
        if self.device is None:
            self.device = u2.connect()
            self.node = NodeDetector(self.device)
        return self.device

    def refresh(self) -> 'HybridDetector':
        """刷新节点树"""
        self.connect()
        self.node.refresh()
        return self

    def find(self, query: str, use_ocr_fallback: bool = True) -> Optional[DetectedElement]:
        """
        查找元素 - 节点优先

        Args:
            query: 要查找的文本或 resource-id (可以用 #id:xxx 前缀指定 id)
            use_ocr_fallback: node 找不到是否用 OCR 兜底

        Returns:
            DetectedElement 或 None
        """
        # 检查是否是 id 查询
        if query.startswith('#id:'):
            partial_id = query[4:]
            result = self.node.find_by_id_contains(partial_id)
            if result:
                logger.info(f"[Node] 找到 id 包含 '{partial_id}': {result.text}")
                return result
            return None

        # 先尝试 node
        result = self.node.find_by_keyword(query)
        if result:
            logger.info(f"[Node] 找到 '{query}': {result.text}")
            return result

        # OCR 兜底
        if use_ocr_fallback:
            result = self.ocr.find_text(self.device, query)
            if result:
                logger.info(f"[OCR] 找到 '{query}': {result.text}")
                return result

        return None

    def click(self, query: str, use_ocr_fallback: bool = True) -> bool:
        """
        查找并点击元素

        Returns:
            是否成功点击
        """
        elem = self.find(query, use_ocr_fallback)
        if elem:
            x, y = elem.center
            self.device.click(x, y)
            logger.info(f"点击 ({x}, {y}): {elem.text}")
            return True
        logger.warning(f"未找到元素: {query}")
        return False

    def detect(self) -> str:
        """检测页面状态"""
        # 刷新
        self.refresh()

        # 收集文本
        all_text = set()
        for elem in self.node.find_all_clickable():
            if elem.text:
                all_text.add(elem.text)

        logger.info(f"检测页面: 可点击元素={len(all_text)}")

        # 检查每个页面特征
        for page_name, signature in self.PAGE_SIGNATURES.items():
            matches = 0
            matched_keywords = []

            for keyword in signature['keywords']:
                if keyword in all_text:
                    matches += 1
                    matched_keywords.append(keyword)

            if matches >= signature['min_match']:
                logger.info(f"页面检测: {page_name} (匹配 {matched_keywords})")
                return page_name

        return 'UNKNOWN'

    def get_clickable_elements(self) -> List[DetectedElement]:
        """获取所有可点击元素"""
        return self.node.find_all_clickable()


def test_hybrid_detector():
    """测试混合检测器"""
    print('=== 测试混合检测器 ===')

    device = u2.connect()
    detector = HybridDetector(device)

    # 打开微信
    device.app_start('com.tencent.mm')
    time.sleep(3)

    # 刷新节点
    detector.refresh()

    print("\n1. Node 测试:")
    clickable = detector.node.find_all_clickable()
    print(f"   可点击元素: {len(clickable)}")
    for c in clickable[:10]:
        print(f"   {c}")

    # 测试 id 查找
    print("\n2. ID 查找测试:")
    for tid in ['ok_btn', 'cancel', 'title', 'send']:
        result = detector.node.find_by_id_contains(tid)
        print(f"   {tid}: {result}")

    # 测试关键词查找
    print("\n3. 关键词查找测试:")
    for kw in ['微信', '通讯录', '发现', '我']:
        result = detector.node.find_by_keyword(kw)
        print(f"   {kw}: {result}")

    # 测试 OCR 查找
    print("\n4. OCR 测试:")
    ocr_result = detector.ocr.find_text(device, '微信')
    print(f"   '微信': {ocr_result}")

    # 测试混合查找
    print("\n5. 混合查找测试:")
    result = detector.find('发现')
    print(f"   '发现': {result}")

    result = detector.find('#id:mm')
    print(f"   '#id:mm': {result}")

    print("\n=== 测试完成 ===")


if __name__ == '__main__':
    test_hybrid_detector()