"""
OCR 模块 - 本地文字识别
支持 EasyOCR 和 Pytesseract 作为备选

依赖:
    - easyocr (推荐，本地运行)
    - pytesseract (备选，需要安装 Tesseract OCR)
"""

import os
import time
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
import logging

from utils.logger import get_logger

logger = get_logger(__name__)

# 全局 OCR 引擎实例
_ocr_engine = None
_ocr_available = False


class OCRResult:
    """OCR 识别结果"""

    def __init__(self, text: str, bbox: List[Tuple[int, int]], confidence: float = 1.0):
        self.text = text
        self.bbox = bbox  # 四角坐标 [(x1,y1), (x2,y2), (x3,y3), (x4,y4)]
        self.confidence = confidence

        # 计算中心点
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        self.center_x = int(sum(xs) / 4)
        self.center_y = int(sum(ys) / 4)

    def __repr__(self):
        return f"OCRResult(text='{self.text[:20]}...' at ({self.center_x}, {self.center_y}))"


def _init_easyocr():
    """初始化 EasyOCR"""
    global _ocr_engine, _ocr_available

    try:
        import easyocr
        logger.info("初始化 EasyOCR...")

        # 模型路径：项目根目录下的 models/easyocr
        project_root = Path(__file__).parent.parent
        model_path = project_root / "models" / "easyocr"

        # 如果本地模型存在，使用本地模型
        if model_path.exists():
            logger.info(f"使用本地模型: {model_path}")
            _ocr_engine = easyocr.Reader(
                ['ch_sim', 'en'],
                gpu=False,
                verbose=False,
                model_storage_directory=str(model_path)
            )
        else:
            logger.info("本地模型不存在，使用默认路径")
            _ocr_engine = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False, model_storage_directory=str(model_path))

        _ocr_available = True
        logger.info("EasyOCR 初始化成功")
        return True

    except ImportError:
        logger.warning("EasyOCR 未安装")
    except Exception as e:
        logger.warning(f"EasyOCR 初始化失败: {e}")

    return False


def _init_tesseract():
    """初始化 Tesseract (备选方案)"""
    try:
        import pytesseract
        # 检查 Tesseract 是否可用
        version = pytesseract.get_tesseract_version()
        logger.info(f"Tesseract 版本: {version}")
        return True
    except ImportError:
        logger.warning("Pytesseract 未安装")
    except Exception as e:
        logger.warning(f"Tesseract 不可用: {e}")

    return False


def init_ocr() -> bool:
    """
    初始化 OCR 引擎

    Returns:
        是否初始化成功
    """
    # 优先尝试 EasyOCR
    if _init_easyocr():
        return True

    # 备选 Tesseract
    if _init_tesseract():
        global _ocr_engine, _ocr_available
        _ocr_engine = 'tesseract'
        _ocr_available = True
        return True

        logger.error("无可用的 OCR 引擎")
        return False


def ocr_image(image_path: str, lang: Optional[List[str]] = None) -> List[OCRResult]:
    """
    对图片进行 OCR 识别

    Args:
        image_path: 图片路径
        lang: 语言列表，默认 ['ch_sim', 'en']

    Returns:
        OCRResult 列表
    """
    global _ocr_engine, _ocr_available

    # 延迟初始化
    if not _ocr_available:
        if not init_ocr():
            logger.error("OCR 引擎初始化失败")
            return []

    if _ocr_engine is None or _ocr_engine == 'tesseract':
        logger.error("Tesseract 暂未实现")
        return []

    try:
        import easyocr
        if isinstance(_ocr_engine, easyocr.Reader):
            results = _ocr_engine.readtext(image_path)
            return [OCRResult(text=r[1], bbox=r[0], confidence=r[2]) for r in results]
    except Exception as e:
        logger.error(f"OCR 识别失败: {e}")

    return []


def find_text(results: List[OCRResult], keyword: str) -> Optional[OCRResult]:
    """
    在 OCR 结果中查找包含关键词的结果

    Args:
        results: OCR 结果列表
        keyword: 关键词

    Returns:
        匹配的 OCRResult 或 None
    """
    for r in results:
        if keyword in r.text:
            return r
    return None


def find_all_text(results: List[OCRResult], keyword: str) -> List[OCRResult]:
    """
    在 OCR 结果中查找所有包含关键词的结果

    Args:
        results: OCR 结果列表
        keyword: 关键词

    Returns:
        匹配的 OCRResult 列表
    """
    return [r for r in results if keyword in r.text]


# 注意: 不在这里自动初始化 OCR
# 如需使用 OCR，请先调用 init_ocr() 或直接调用 ocr_image() (会自动初始化)


if __name__ == "__main__":
    # 测试 OCR
    import sys

    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        print("用法: python ocr.py <image_path>")
        sys.exit(1)

    print(f"识别图片: {image_path}")
    results = ocr_image(image_path)

    print(f"\n识别到 {len(results)} 个文字区域:")
    for r in results:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
