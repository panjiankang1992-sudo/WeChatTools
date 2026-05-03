"""
OCR 模块 - 使用 RapidOCR (快速轻量)

依赖:
    - rapidocr
    - onnxruntime
"""

import os
import time
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

# RapidOCR 引擎
_rapid_reader = None


@dataclass
class OCRResult:
    """OCR 识别结果"""
    text: str
    confidence: float
    bounds: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    center_x: int
    center_y: int

    def __repr__(self):
        return f"OCRResult('{self.text[:20]}' @ ({self.center_x}, {self.center_y}))"


def _get_rapid_reader():
    """获取 RapidOCR 实例"""
    global _rapid_reader
    if _rapid_reader is None:
        try:
            from rapidocr import RapidOCR
            logger.info("初始化 RapidOCR...")
            _rapid_reader = RapidOCR()
            logger.info("RapidOCR 初始化成功")
        except ImportError:
            logger.error("RapidOCR 未安装，请运行: pip install rapidocr onnxruntime")
            raise
    return _rapid_reader


def ocr_image(image_path: str, lang: Optional[List[str]] = None) -> List[OCRResult]:
    """
    对图片进行 OCR 识别 (使用 RapidOCR)

    Args:
        image_path: 图片路径
        lang: 保留参数，兼容其他 OCR

    Returns:
        OCRResult 列表
    """
    reader = _get_rapid_reader()

    try:
        result = reader(image_path)

        # result 是 RapidOCROutput 对象
        # result.boxes: np.ndarray, result.txts: Tuple[str], result.scores: Tuple[float]
        if result is None or len(result) == 0:
            return []

        results = []
        boxes = result.boxes
        txts = result.txts
        scores = result.scores

        for i, (box, text) in enumerate(zip(boxes, txts)):
            if text and box is not None:
                conf = scores[i] if i < len(scores) else 1.0
                # box: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                if isinstance(box, np.ndarray):
                    box = box.tolist()
                x1 = int(min(p[0] for p in box))
                y1 = int(min(p[1] for p in box))
                x2 = int(max(p[0] for p in box))
                y2 = int(max(p[1] for p in box))
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                results.append(OCRResult(
                    text=text,
                    confidence=conf,
                    bounds=(x1, y1, x2, y2),
                    center_x=cx,
                    center_y=cy
                ))

        return results

    except Exception as e:
        logger.error(f"RapidOCR 识别失败: {e}")
        return []


def find_text(results: List[OCRResult], keyword: str) -> Optional[OCRResult]:
    """在 OCR 结果中查找包含关键词的结果"""
    for r in results:
        if keyword in r.text:
            return r
    return None


def find_all_text(results: List[OCRResult], keyword: str) -> List[OCRResult]:
    """在 OCR 结果中查找所有包含关键词的结果"""
    return [r for r in results if keyword in r.text]


def test_ocr():
    """测试 OCR"""
    import sys
    sys.path.insert(0, 'src')
    import uiautomator2 as u2
    import tempfile

    print("=== 测试 RapidOCR ===")

    device = u2.connect()
    temp_path = os.path.join(tempfile.gettempdir(), 'test_ocr.png')
    device.screenshot(temp_path)

    import time
    start = time.time()
    results = ocr_image(temp_path)
    elapsed = time.time() - start

    print(f"\n识别时间: {elapsed:.2f}s")
    print(f"结果数量: {len(results)}")

    print("\n识别结果:")
    for r in results[:15]:
        print(f"  [{r.confidence:.2f}] {r.text} @ ({r.center_x}, {r.center_y})")


if __name__ == "__main__":
    import sys
    import tempfile

    sys.path.insert(0, 'src')

    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        import uiautomator2 as u2
        device = u2.connect()
        image_path = os.path.join(tempfile.gettempdir(), 'test_ocr.png')
        device.screenshot(image_path)

    print(f"识别图片: {image_path}")

    import time
    start = time.time()
    results = ocr_image(image_path)
    elapsed = time.time() - start

    print(f"\n识别时间: {elapsed:.2f}s")
    print(f"识别到 {len(results)} 个文字区域:")
    for r in results:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")