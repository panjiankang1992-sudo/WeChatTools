"""
页面状态检测模块

通过 OCR 识别页面状态，支持微信各页面的自动识别
包含多区域 OCR、置信度评分、重试逻辑等功能
"""

import time
import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, List, Dict
from enum import Enum
import logging

from models.moment import PageState, PAGE_STATE_KEYWORDS
from utils.adb import ADB
from services.ocr import OCRResult, ocr_image, init_ocr

logger = logging.getLogger(__name__)


class PageDetector:
    """页面状态检测器"""

    # OCR 结果缓存时间（秒）
    CACHE_TTL = 2

    # 置信度阈值
    CONFIDENCE_THRESHOLD = 0.5

    # 多区域定义（比例坐标）
    REGIONS = {
        'top_bar': (0.0, 0.0, 1.0, 0.1),      # 顶部标题栏
        'bottom_nav': (0.0, 0.9, 1.0, 1.0),   # 底部导航栏
        'center': (0.2, 0.2, 0.8, 0.8),       # 中间内容区
        'left_side': (0.0, 0.1, 0.2, 0.9),    # 左侧日期栏
        'right_side': (0.7, 0.1, 1.0, 0.9),    # 右侧内容栏
    }

    def __init__(self, adb: ADB, ocr_results: Optional[List[OCRResult]] = None):
        """
        初始化页面检测器

        Args:
            adb: ADB 实例
            ocr_results: 可选的预 OCR 结果
        """
        self.adb = adb
        self._ocr_results = ocr_results
        self._last_screenshot = ''
        self._last_detect_time = 0
        self._initialized = False
        self._last_state = PageState.UNKNOWN
        self._consecutive_failures = 0

    def _ensure_ocr_initialized(self):
        """确保 OCR 已初始化"""
        if not self._initialized:
            try:
                init_ocr()
                self._initialized = True
            except Exception as e:
                logger.warning(f"OCR 初始化失败，使用模拟模式: {e}")
                self._initialized = True  # 标记已初始化避免重复尝试

    def _crop_region(self, image_path: str, region: Tuple[float, float, float, float]) -> str:
        """
        裁剪图片区域

        Args:
            image_path: 原图路径
            region: (x1_ratio, y1_ratio, x2_ratio, y2_ratio)

        Returns:
            裁剪后的图片路径
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return image_path

            h, w = img.shape[:2]
            x1 = int(region[0] * w)
            y1 = int(region[1] * h)
            x2 = int(region[2] * w)
            y2 = int(region[3] * h)

            cropped = img[y1:y2, x1:x2]
            output_path = image_path.replace('.png', f'_crop_{region[0]}_{region[1]}.png')
            cv2.imwrite(output_path, cropped)
            return output_path
        except Exception as e:
            logger.warning(f"裁剪图片失败: {e}")
            return image_path

    def capture_and_detect(self, screenshot_path: Optional[str] = None,
                         use_regions: bool = False) -> PageState:
        """
        截图并检测页面状态

        Args:
            screenshot_path: 可选的截图保存路径
            use_regions: 是否使用多区域 OCR

        Returns:
            页面状态
        """
        import tempfile
        import os

        if screenshot_path is None:
            # 使用系统临时目录（跨平台兼容）
            screenshot_path = os.path.join(tempfile.gettempdir(), 'page_detect_screenshot.png')

        # 截图
        success = self.adb.screenshot(screenshot_path)
        if not success:
            logger.error("截图失败")
            return PageState.UNKNOWN

        self._last_screenshot = screenshot_path

        if use_regions:
            # 多区域 OCR - 只识别相关区域提率
            self._ocr_results = self._ocr_regions(screenshot_path)
        else:
            # 全图 OCR
            self._ocr_results = ocr_image(screenshot_path)

        # 检测状态
        state = self.detect_state()

        # 更新连续失败计数
        if state == PageState.UNKNOWN:
            self._consecutive_failures += 1
        else:
            self._consecutive_failures = 0

        self._last_state = state
        return state

    def _ocr_regions(self, screenshot_path: str) -> List[OCRResult]:
        """
        多区域 OCR

        根据不同页面状态，优先识别相关区域

        Args:
            screenshot_path: 截图路径

        Returns:
            OCR 结果列表
        """
        self._ensure_ocr_initialized()

        all_results = []

        # 优先识别顶部标题栏（大部分页面都有标题）
        top_bar_path = self._crop_region(screenshot_path, self.REGIONS['top_bar'])
        results = ocr_image(top_bar_path)
        all_results.extend(results)

        # 如果顶部没有识别到，尝试其他区域
        if not results or all(r.confidence < self.CONFIDENCE_THRESHOLD for r in results):
            # 底部导航栏
            bottom_path = self._crop_region(screenshot_path, self.REGIONS['bottom_nav'])
            results = ocr_image(bottom_path)
            all_results.extend(results)

            # 左侧日期栏（朋友圈页面特征）
            left_path = self._crop_region(screenshot_path, self.REGIONS['left_side'])
            results = ocr_image(left_path)
            all_results.extend(results)

        return all_results

    def get_confidence(self) -> float:
        """
        获取当前检测置信度

        Returns:
            置信度 (0-1)
        """
        if not self._ocr_results:
            return 0.0

        if not self._ocr_results:
            return 0.0

        # 基于识别到的文字数量和平均置信度
        text_count = len([r for r in self._ocr_results if r.confidence >= self.CONFIDENCE_THRESHOLD])
        avg_confidence = sum(r.confidence for r in self._ocr_results) / len(self._ocr_results) if self._ocr_results else 0

        # 综合评分
        confidence = min(1.0, (text_count * 0.1 + avg_confidence * 0.9))
        return confidence

    def detect_state(self, ocr_results: Optional[List[OCRResult]] = None) -> PageState:
        """
        根据 OCR 结果检测页面状态

        Args:
            ocr_results: 可选的 OCR 结果，优先使用

        Returns:
            页面状态
        """
        self._ensure_ocr_initialized()

        if ocr_results is not None:
            self._ocr_results = ocr_results
        elif self._ocr_results is None:
            logger.error("没有 OCR 结果可用")
            return PageState.UNKNOWN

        # 提取所有文字
        texts = [r.text for r in self._ocr_results]

        logger.debug(f"OCR 识别到文字: {texts[:10]}...")  # 只打印前10个

        # 按优先级匹配页面状态
        return self._match_page_state(texts)

    def _match_page_state(self, texts: List[str]) -> PageState:
        """
        匹配页面状态

        Args:
            texts: 识别到的文字列表

        Returns:
            页面状态
        """
        # 构建所有文字的组合字符串，用于关键词匹配
        all_text = ''.join(texts)

        # 按优先级检测（从最具体到最一般）

        # 0. 微信主页 - 底部导航栏 (优先检测，因为"发现"会误匹配)
        nav_keywords = ['微信', '通讯录', '发现', '我']
        matched = sum(1 for kw in nav_keywords if kw in texts)
        logger.info(f"导航栏匹配: {matched}/4, keywords: {[kw for kw in nav_keywords if kw in texts]}")
        if matched >= 2:
            return PageState.MAIN_HOME

        # 1. 发布编辑页 - 特征最明显
        if '这一刻的想法' in all_text or '所在位置' in all_text:
            if '提醒谁看' in all_text:
                return PageState.POST_EDIT

        # 2. 相册选择页
        if '拍摄' in texts and '从相册选择' in texts and '取消' in texts:
            return PageState.ALBUM_SELECT

        # 3. 图片视频页
        if '图片和视频' in all_text:
            return PageState.MEDIA_GALLERY

        # 4. 详情页
        if '详情' in all_text and len(texts) < 20:
            return PageState.DETAIL

        # 5. 我的朋友圈 - 左侧日期标签
        date_keywords = ['今天', '昨天', '前天']
        if any(kw in texts for kw in date_keywords) and '朋友圈' in all_text:
            return PageState.MY_MOMENTS

        # 6. 相册页
        if '相册' in all_text and '我的朋友圈' in all_text:
            return PageState.ALBUM

        # 7. 发现页 - 只有在确定不是主页后才检查
        if '发现' in all_text and '朋友圈' in texts:
            return PageState.DISCOVER

        # 8. 我页面
        if '服务' in texts and '收藏' in texts and '朋友圈' in texts:
            return PageState.ME

        # 9. 微信主页 - 底部导航栏
        nav_keywords = ['微信', '通讯录', '发现', '我']
        matched = sum(1 for kw in nav_keywords if kw in texts)
        logger.info(f"导航栏匹配: {matched}/4, keywords: {[kw for kw in nav_keywords if kw in texts]}")
        if matched >= 2:
            return PageState.MAIN_HOME

        # 10. 微信主页变体 - 显示数字如"微信(5)"
        if any('微信' in t for t in texts) and any('(' in t or ')' in t for t in texts):
            logger.info("检测到微信主页变体 (带数字)")
            return PageState.MAIN_HOME

        # 11. 文件夹页/文件选择页 - 显示文件管理或文件名
        file_keywords = ['文件管理', 'Internal', 'SD card', 'Download', 'Documents']
        if any(kw in all_text for kw in file_keywords):
            return PageState.FOLDER

        logger.warning(f"无法识别页面状态，文字: {texts[:5]}...")
        return PageState.UNKNOWN

    def detect_with_retry(self, max_retries: int = 3, wait_seconds: int = 2) -> PageState:
        """
        带重试的页面检测

        Args:
            max_retries: 最大重试次数
            wait_seconds: 重试间隔

        Returns:
            页面状态
        """
        for attempt in range(max_retries):
            state = self.capture_and_detect()
            if state != PageState.UNKNOWN:
                return state

            if attempt < max_retries - 1:
                logger.info(f"页面检测失败，{wait_seconds}秒后重试... ({attempt + 1}/{max_retries})")
                time.sleep(wait_seconds)

        logger.error(f"页面检测重试{max_retries}次后仍失败")
        return PageState.UNKNOWN

    def wait_for_state(self, target_state: PageState, timeout: int = 30) -> bool:
        """
        等待页面到达目标状态

        Args:
            target_state: 目标状态
            timeout: 超时秒数

        Returns:
            是否成功到达
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            state = self.capture_and_detect()
            if state == target_state:
                return True
            time.sleep(1)

        logger.warning(f"等待页面状态 {target_state} 超时")
        return False

    def get_text_positions(self, keywords: List[str]) -> List[Tuple[int, int]]:
        """
        获取包含关键词的文字位置

        Args:
            keywords: 关键词列表

        Returns:
            [(x, y), ...] 位置列表
        """
        if self._ocr_results is None:
            return []

        positions = []
        for result in self._ocr_results:
            for keyword in keywords:
                if keyword in result.text:
                    positions.append((result.center_x, result.center_y))

        return positions

    def find_keyword_position(self, keyword: str) -> Optional[Tuple[int, int]]:
        """
        查找关键词的位置

        Args:
            keyword: 关键词

        Returns:
            (x, y) 位置或 None
        """
        positions = self.get_text_positions([keyword])
        return positions[0] if positions else None


def detect_current_state(adb: ADB, screenshot_path: str = '/tmp/state_detect.png') -> PageState:
    """
    便捷函数：检测当前页面状态

    Args:
        adb: ADB 实例
        screenshot_path: 截图保存路径

    Returns:
        页面状态
    """
    detector = PageDetector(adb)
    return detector.capture_and_detect(screenshot_path)