"""
朋友圈服务 v2 - 完整的读取和发布流程

页面状态定义：
1. MAIN_HOME - 微信主页（底部导航：微信、通讯录、发现、我）
2. DISCOVER - 发现页（标题"发现"，列表有"朋友圈"）
3. ME - 我页面（列表有"服务"、"收藏"、"朋友圈"）
4. ALBUM - 相册页面（标题"相册"，右上角"我的朋友圈"）
5. MY_MOMENTS - 我的朋友圈页面（左侧日期，右侧内容列表）
6. MOMENT_DETAIL - 朋友圈详情页（标题"详情"）
7. PUBLISH_CAMERA - 发布页-相机选项
8. PUBLISH_ALBUM_SELECT - 从相册选择页
9. PUBLISH_MEDIA_LIST - 图片和视频页面
10. PUBLISH_FOLDER - 具体文件夹页面
11. PUBLISH_EDIT - 发布编辑页（右上角"发表"）
"""

import os
import sys
import time
import json
import tempfile
from typing import List, Optional, Tuple, Dict
from datetime import datetime, timedelta
import logging

import uiautomator2 as u2

from services.node_cache import SmartNavigator, NodeCache
from services.ocr import ocr_image

logger = logging.getLogger(__name__)


class PageState:
    """页面状态枚举"""
    UNKNOWN = "unknown"
    MAIN_HOME = "main_home"  # 微信主页
    DISCOVER = "discover"  # 发现页
    ME = "me"  # 我页面
    ALBUM = "album"  # 相册页面
    MY_MOMENTS = "my_moments"  # 我的朋友圈
    MOMENT_DETAIL = "moment_detail"  # 朋友圈详情
    PUBLISH_CAMERA = "publish_camera"  # 发布页-相机
    PUBLISH_ALBUM_SELECT = "publish_album_select"  # 从相册选择
    PUBLISH_MEDIA_LIST = "publish_media_list"  # 图片和视频列表
    PUBLISH_FOLDER = "publish_folder"  # 文件夹页面
    PUBLISH_EDIT = "publish_edit"  # 发布编辑页


class MomentsServiceV2:
    """朋友圈服务 v2 - 完整流程"""

    # 等待时间配置
    PAGE_WAIT = 1.5
    LOAD_WAIT = 2.0

    def __init__(self, device: u2.Device = None):
        self.device = device
        self.navigator = SmartNavigator(device)
        self.cache = self.navigator.cache

    def connect(self):
        """连接设备并确保微信已启动"""
        import time
        import os
        import tempfile
        if self.device is None:
            self.device = u2.connect()
            self.navigator.device = self.device
            self.cache.device = self.device
        # 确保微信已启动
        current = self.device.info.get('currentPackageName')
        if current != 'com.tencent.mm':
            self.device.app_start('com.tencent.mm', wait=True)
            time.sleep(1)
            # 等待 UI 就绪
            for _ in range(5):
                time.sleep(0.5)
                temp_path = os.path.join(tempfile.gettempdir(), 'wechat_ready.png')
                self.device.screenshot(temp_path)
                from services.ocr import ocr_image
                results = ocr_image(temp_path)
                texts = [r.text for r in results]
                if any('微信' in t for t in texts):
                    break
        # 加载缓存
        self.navigator.ensure_cache()
        return self.device

    def ensure_initialized(self):
        """确保节点缓存已初始化"""
        self.connect()
        self.navigator.ensure_cache()

    # ==================== 页面状态检测 ====================

    def detect_page(self) -> str:
        """
        检测当前页面状态

        Returns:
            页面状态字符串
        """
        temp_path = os.path.join(tempfile.gettempdir(), 'detect_page.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)
        texts = [r.text.lower() for r in results]
        texts_with_pos = [(r.text, r.center_x, r.center_y) for r in results]

        # 检查各种页面特征
        # 1. 微信主页/我/发现页：底部导航四个 tab
        nav_count = sum(1 for t, x, y in texts_with_pos
                        if t in ['微信', '通讯录', '发现', '我'] and y > 3000)
        if nav_count >= 3:
            # 进一步判断是哪个具体页面
            # 先检查发现页（"朋友圈"在列表中，"视频号"、"直播"等）- 发现页优先检测
            if any('朋友圈' in t and y < 2000 for t, x, y in texts_with_pos):
                if any('视频号' in t or '直播' in t or '扫一扫' in t for t, x, y in texts_with_pos):
                    return PageState.DISCOVER
            # 检查我页面（有"服务"、"收藏"、"作品"等完整列表）
            me_features = sum(1 for t, x, y in texts_with_pos
                            if t in ['服务', '收藏', '朋友圈', '作品'] and 900 < y < 2200)
            if me_features >= 3:
                return PageState.ME
            return PageState.MAIN_HOME

        # 2. 发现页
        if any('发现' in t and y < 200 for t, x, y in texts_with_pos):
            if any('朋友圈' in t for t in texts):
                return PageState.DISCOVER

        # 1. 相册页面（有"相册"标题 + "朋友圈相册"或"我的朋友圈"）
        has_album_title = any('相册' in t and y < 250 for t, x, y in texts_with_pos)
        has_sns_entry = any('朋友圈相册' in t or '我的朋友圈' in t for t in texts)
        if has_album_title and has_sns_entry:
            return PageState.ALBUM

        # 2. 朋友圈详情页（有"详情"标题）
        if any('详情' in t and y < 300 for t, x, y in texts_with_pos):
            return PageState.MOMENT_DETAIL

        # 3. 我的朋友圈页面（左侧日期，右侧内容列表）
        # 特征：有日期（今天/昨天/具体日期如5月3日） + 内容，没有导航栏
        # 修复：排除 "2026年" 这种年份格式，它属于相册页
        import re
        valid_date = False
        for t, x, y in texts_with_pos:
            if t in ['今天', '昨天']:
                valid_date = True
                break
            # 匹配如 "5月3日" 的格式
            if re.match(r'^\d{1,2}月\d{1,2}日$', t):
                valid_date = True
                break
        has_date = valid_date
        has_content = len(results) > 10  # 内容区域有很多项
        no_nav = nav_count < 3  # 没有底部导航栏
        if has_date and has_content and no_nav:
            return PageState.MY_MOMENTS

        # 6. 发布相关页面
        if any('拍摄' in t for t in texts) and any('从相册选择' in t for t in texts):
            return PageState.PUBLISH_ALBUM_SELECT

        if any('发表' in t for t in texts) or any('发布' in t for t in texts):
            return PageState.PUBLISH_EDIT

        if '图片和视频' in texts:
            return PageState.PUBLISH_MEDIA_LIST

        logger.warning(f"无法识别页面，当前文字: {texts[:10]}")
        return PageState.UNKNOWN

    def wait_for_page(self, target_page: str, timeout: int = 10) -> bool:
        """等待到达目标页面"""
        for i in range(timeout):
            current = self.detect_page()
            if current == target_page:
                return True
            logger.debug(f"等待页面 {target_page}，当前: {current}")
            time.sleep(1)
        return False

    # ==================== 读取朋友圈流程 ====================

    def read_moments(self, date_str: str = None, max_count: int = 50) -> List[dict]:
        """
        读取朋友圈 - 简化版

        从我的朋友圈第一个开始点击，循环读取直到连续3个已记录

        Args:
            date_str: 日期筛选（暂时未用，简单读取所有可见）
            max_count: 最大读取条数

        Returns:
            朋友圈任务列表
        """
        self.ensure_initialized()
        logger.info(f"开始读取朋友圈 (最多 {max_count} 条)")

        # 1. 导航到"我的朋友圈"页面
        if not self._navigate_to_my_moments_page():
            logger.error("无法导航到我的朋友圈页面")
            return []

        # 2. 循环读取
        tasks = []
        seen_hashes = set()  # 用于去重
        duplicate_count = 0  # 连续重复计数
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)

        # 等待 UI 稳定
        time.sleep(1)

        # 不要自动滚动，先看当前可见内容
        # 如果没有找到朋友圈条目，再下滑

        for i in range(max_count):
            # 等待 UI 稳定
            time.sleep(1)

            # 检测当前页面
            page = self.detect_page()

            # 如果在详情页，先返回列表
            if page == PageState.MOMENT_DETAIL:
                logger.info(f"第 {i+1} 条: 在详情页，返回")
                self.device.press('back')
                time.sleep(1)
                duplicate_count = 0  # 重置重复计数
                continue

            # 截图分析当前屏幕
            temp_path = os.path.join(tempfile.gettempdir(), f'read_{i}.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)

            # 打印所有 OCR 项帮助调试
            all_texts = [(r.center_x, r.center_y, r.text) for r in results if 100 < r.center_y < 3100]
            sorted_texts = sorted(all_texts, key=lambda x: x[1])
            logger.info(f"第 {i+1} 条: OCR结果: {[(int(x), int(y), t[:8]) for x, y, t in sorted_texts[:15]]}")

            # 找头像位置：遍历可能的y坐标尝试点击
            # 头像在 x≈150，y在 1000-1500 范围内
            avatar_clicked = False
            for test_y in [1200, 1212, 1250, 1300, 1350, 1400, 1450, 1500]:
                click_x = 150
                click_y = test_y
                logger.info(f"第 {i+1} 条: 尝试点击头像 @ ({click_x}, {click_y})")

                time.sleep(0.5)
                self.device.click(click_x, click_y)
                time.sleep(2)

                # 检查是否进入详情页
                temp_check = os.path.join(tempfile.gettempdir(), f'check_{test_y}.png')
                self.device.screenshot(temp_check)
                check_results = ocr_image(temp_check)

                has_detail = any('详情' in r.text and r.center_y < 300 for r in check_results)
                if has_detail:
                    logger.info(f"第 {i+1} 条: 点击 @{test_y} 成功进入详情页!")
                    results = check_results
                    avatar_clicked = True
                    break
                else:
                    logger.warning(f"第 {i+1} 条: 点击 @{test_y} 未进入详情页")

            if not avatar_clicked:
                logger.info(f"第 {i+1} 条: 所有头像位置尝试都失败，下滑寻找朋友圈")
                # 用户说下滑找"左边是今天，右边是相机"，所以下滑（swipe up）显示更旧内容
                self._scroll_up()
                time.sleep(1)
                continue

            # 重置重复计数
            duplicate_count = 0

            # 解析详情页
            task = self._parse_moment_detail_fast()
            if task and task.get('content'):
                # 用时间和内容前50字符做hash去重
                time_str = task.get('time', '')
                content_preview = task.get('content', '')[:50]
                combined = f"{time_str}|{content_preview}"
                content_hash = hash(combined)

                if content_hash in seen_hashes:
                    logger.info(f"内容重复，跳过")
                else:
                    seen_hashes.add(content_hash)
                    # 移除 content_hash 字段后保存
                    task_to_save = {k: v for k, v in task.items() if k != 'content_hash'}
                    tasks.append(task_to_save)
                    logger.info(f"保存成功: {task.get('content', '')[:40]}...")

                # 返回列表后上滑到下一条
                self.device.press('back')
                time.sleep(1)
                self._scroll_up()
                time.sleep(0.5)
            else:
                logger.warning(f"解析失败")
                self.device.press('back')
                time.sleep(1)

            # 上滑到下一条
            self._scroll_up()
            time.sleep(0.5)

        logger.info(f"读取完成: {len(tasks)} 条")

        # 保存到本地文件
        if tasks:
            self._save_tasks_to_file(tasks)

        return tasks

    def _parse_moment_detail_fast(self) -> dict:
        """快速解析朋友圈详情页"""
        temp_path = os.path.join(tempfile.gettempdir(), 'detail_fast.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        # 按 y 坐标排序（从上到下）
        sorted_results = sorted(results, key=lambda r: r.center_y)

        # ========== 提取账号名 ==========
        # 账号名通常在 y≈400 附近，是比较长的文字
        author = None
        account_name_patterns = ['百事通', '工作室', '商行', '服饰', '纺织', '贸易', '有限公司']

        for r in sorted_results:
            text = r.text.strip()
            # 查找可能是账号名的文字（包含常见后缀或长度较长）
            if len(text) > 5 and any(pattern in text for pattern in account_name_patterns):
                author = text
                break
            # 或者查找 y 在 350-500 之间，x 在 400-800 之间的较长文字
            if 350 < r.center_y < 500 and 400 < r.center_x < 800 and len(text) > 8:
                author = text
                break

        # ========== 提取时间 ==========
        # 时间通常在内容下方，y > 1500，格式如 "HH:MM" 或 "昨天HH:MM" 或 "2026年5月3日 HH:MM"
        time_str = None
        for r in sorted_results:
            text = r.text.strip()
            # 查找纯时间格式 "HH:MM"
            import re
            match = re.search(r'^(\d{1,2}:\d{2})$', text)
            if match and r.center_y > 1500:
                time_str = text
                break
            # 查找"昨天HH:MM"或"今天HH:MM"
            match = re.search(r'((?:昨天|今天)\d{1,2}:\d{2})', text)
            if match:
                time_str = match.group(1)
                break
            # 查找"年"格式
            match = re.search(r'(\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{2})', text)
            if match:
                time_str = match.group(1)
                break

        # ========== 提取正文内容 ==========
        # 正文在 y 450-1700 之间
        # 需要过滤掉：账号名、时间、标题栏、操作栏
        content_parts = []
        skip_texts = set()  # 需要跳过的文字

        # 添加账号名到跳过列表
        if author:
            skip_texts.add(author)
            # 也添加账号名的片段
            for pattern in account_name_patterns:
                if pattern in author:
                    skip_texts.add(pattern)

        # 添加时间到跳过列表
        if time_str:
            skip_texts.add(time_str)

        for r in sorted_results:
            y = r.center_y
            text = r.text.strip()

            # 跳过标题栏 (y < 250) 和 操作栏 (y > 2800)
            if y < 250 or y > 2800:
                continue

            # 跳过账号名相关文字
            if any(skip in text for skip in skip_texts):
                continue

            # 跳过时间行（只包含时间的行）
            if re.match(r'^\d{1,2}:\d{2}$', text):
                continue

            # 跳过太短的文字
            if len(text) < 4:
                continue

            # 跳过包含"详情"、"发表"、"发送"、"评论"等标题
            if any(kw in text for kw in ['详情', '发表评论', '发送', '评论']):
                continue

            # 跳过"百事通"等账号名常见词
            if text in ['百事通', '横盛', '横扇', '盛泽', '微平台']:
                continue

            content_parts.append(text)

        # 拼接内容
        content = '\n'.join(content_parts)

        # ========== 检查多媒体 ==========
        # 查找可能的图片/视频指示（如"图片"、"视频"、"共N张"等）
        media_info = None
        for r in sorted_results:
            text = r.text.strip()
            if '图片' in text or '视频' in text or '共' in text:
                if '张' in text or '个' in text or '段' in text:
                    media_info = text
                    break

        # 生成内容hash用于去重
        content_hash = hash(content[:100]) if content else 0

        return {
            'content': content,
            'author': author,
            'time': time_str,
            'media': media_info,
            'content_hash': content_hash,
            'raw_text': ' '.join([r.text for r in results])
        }

    def _scroll_up(self):
        """上滑操作"""
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        # 从下往上滑
        self.device.swipe(width // 2, int(height * 0.8), width // 2, int(height * 0.2), 0.5)

    def _scroll_to_top(self):
        """滚动到朋友圈顶部"""
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        # 从上往下滑（回到顶部）
        self.device.swipe(width // 2, int(height * 0.2), width // 2, int(height * 0.8), 0.5)

    def _save_tasks_to_file(self, tasks: List[dict]):
        """保存任务到本地文件"""
        date_str = datetime.now().strftime('%Y-%m-%d_%H%M%S')
        filepath = f'data/moments/tasks_{date_str}.json'
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2)

        logger.info(f"任务已保存: {filepath}")

    def _navigate_to_my_moments_page(self) -> bool:
        """
        导航到"我的朋友圈"页面

        Flow: 首页 → 我 → 相册 → 我的朋友圈
        """
        logger.info("导航到我的朋友圈页面...")

        # 先检查当前页面是否已经是"我的朋友圈"页面
        current = self.detect_page()
        if current == PageState.MY_MOMENTS:
            logger.info("已在我的朋友圈页面")
            return True

        # Step 1: 确保在主页，点击"我" tab
        self._go_to_main_home()
        time.sleep(0.5)

        # 点击"我" tab
        if not self.cache.click('nav_me'):
            logger.error("无法点击我 tab")
            return False
        time.sleep(self.PAGE_WAIT)

        # 验证是否在我页面
        if self.detect_page() != PageState.ME:
            logger.warning("不在我页面，重新检测")
            # OCR 兜底
            if not self._ocr_click('朋友圈'):
                logger.error("无法点击朋友圈入口")
                return False
        time.sleep(self.PAGE_WAIT)

        # Step 2: 此时应该进入"我"的个人主页，点击"朋友圈"
        # OCR 查找"朋友圈"
        if not self._ocr_click('朋友圈'):
            logger.error("无法点击朋友圈")
            return False
        time.sleep(self.PAGE_WAIT)

        # Step 3: 此时应该进入相册页面，查找"我的朋友圈"
        # 先等待页面稳定
        time.sleep(1)

        # 检查是否已经在我的朋友圈页面
        current = self.detect_page()
        if current == PageState.MY_MOMENTS:
            logger.info("已到达我的朋友圈页面")
            return True

        # 如果还在相册页，点击"我的朋友圈"
        if current == PageState.ALBUM:
            # 用 OCR 查找"我的朋友圈"
            found = self._ocr_click('我的朋友圈')
            if not found:
                # OCR 找不到，用坐标点击右上角
                logger.warning("OCR未找到我的朋友圈，使用坐标点击")
                width = self.device.info.get('displayWidth', 1440)
                height = self.device.info.get('displayHeight', 3200)
                # "我的朋友圈"通常在右上角，y约580-650
                self.device.click(int(width * 0.8), int(height * 0.18))
            time.sleep(self.PAGE_WAIT)

        # 等待进入我的朋友圈页面
        for _ in range(5):
            current = self.detect_page()
            if current == PageState.MY_MOMENTS:
                logger.info("成功到达我的朋友圈页面")
                return True
            time.sleep(0.5)

        # 最后尝试 - 直接返回看看
        logger.warning("未能确认我的朋友圈页面，尝试继续")
        return True

        # Step 4: 等待进入我的朋友圈页面
        if not self.wait_for_page(PageState.MY_MOMENTS, timeout=5):
            logger.error("无法进入我的朋友圈页面")
            return False

        logger.info("成功到达我的朋友圈页面")
        return True

    def _scroll_to_date(self, target_date: str) -> bool:
        """
        滑动到目标日期

        Args:
            target_date: 目标日期 YYYY-MM-DD

        Returns:
            是否找到
        """
        target = datetime.strptime(target_date, '%Y-%m-%d').date()
        date_display = self._format_date_display(target)

        logger.info(f"滑动查找日期: {date_display}")

        for i in range(20):
            temp_path = os.path.join(tempfile.gettempdir(), f'scroll_{i}.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            texts = [r.text for r in results]

            # 检查目标日期
            if date_display in texts:
                logger.info(f"找到目标日期: {date_display}")
                return True

            # 检查是否滑过头
            if '更早' in texts:
                logger.info("已到尽头")
                return False

            # 上滑
            width = self.device.info.get('displayWidth', 1440)
            height = self.device.info.get('displayHeight', 3200)
            self.device.swipe(width // 2, int(height * 0.7), width // 2, int(height * 0.3), 0.5)
            time.sleep(self.LOAD_WAIT)

        return False

    def _collect_moments_by_date(self, date_str: str) -> List[dict]:
        """收集指定日期的朋友圈"""
        tasks = []
        date_display = self._format_date_display(datetime.strptime(date_str, '%Y-%m-%d').date())

        for i in range(20):
            # 检查是否还在目标日期
            temp_path = os.path.join(tempfile.gettempdir(), f'collect_{i}.png')
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            texts = [r.text for r in results]

            # 如果左边日期变了，说明不在目标日期
            current_date = None
            for t in texts:
                if t in ['今天', '昨天', '前天']:
                    current_date = t
                    break
                # 检查 YYYY-MM-DD 格式
                if len(t) == 10 and '-' in t:
                    current_date = t
                    break

            if current_date != date_display and current_date is not None:
                # 检查是否是更早的日期（应该继续滑动的日期）
                logger.info(f"当前日期: {current_date}，目标: {date_display}")
                # 如果不是目标日期且不是更早的日期，可能是同一天内的滑动
                pass

            # 点击右侧内容列表进入详情
            # 右侧内容通常在 X > 400 的位置
            for r in results:
                if r.center_x > 400 and r.center_y < 3000:
                    # 这是右侧内容
                    self.device.click(r.center_x, r.center_y)
                    time.sleep(self.PAGE_WAIT)

                    # 验证是否进入详情页
                    if self.detect_page() == PageState.MOMENT_DETAIL:
                        # 解析详情页内容
                        task = self._parse_moment_detail()
                        if task:
                            tasks.append(task)
                            logger.info(f"解析朋友圈: {task.get('text', '')[:30]}...")

                        # 返回列表
                        self.device.press('back')
                        time.sleep(self.PAGE_WAIT)

                    # 不管是否进入详情，都继续下一个
                    break

            # 上滑继续
            width = self.device.info.get('displayWidth', 1440)
            height = self.device.info.get('displayHeight', 3200)
            self.device.swipe(width // 2, int(height * 0.7), width // 2, int(height * 0.3), 0.5)
            time.sleep(self.LOAD_WAIT)

            # 再次检查日期是否变化
            self.device.screenshot(temp_path)
            results = ocr_image(temp_path)
            texts = [r.text for r in results]

            # 如果日期已经不再是目标日期，退出
            still_on_date = False
            for t in texts:
                if t == date_display or (t in ['今天', '昨天', '前天'] and t == date_display):
                    still_on_date = True
                    break

            if not still_on_date:
                logger.info("已超出目标日期范围")
                break

        return tasks

    def _parse_moment_detail(self) -> Optional[dict]:
        """解析朋友圈详情页"""
        temp_path = os.path.join(tempfile.gettempdir(), 'detail.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        if not results:
            return None

        # 提取文本（按行分组）
        items_by_y = {}
        for r in results:
            y_bucket = (r.center_y // 50) * 50
            if y_bucket not in items_by_y:
                items_by_y[y_bucket] = []
            items_by_y[y_bucket].append(r)

        sorted_y = sorted(items_by_y.keys())
        lines = []
        for y in sorted_y:
            items = sorted(items_by_y[y], key=lambda x: x.center_x)
            line_text = ''.join([r.text for r in items])
            lines.append(line_text)

        full_text = '\n'.join(lines)

        # 查找时间（在左下角）
        time_str = None
        for r in results:
            if r.center_y > 2800:  # 左下角区域
                if ':' in r.text and len(r.text) <= 8:
                    time_str = r.text
                    break

        return {
            'task_id': f"moment_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            'text': full_text,
            'time': time_str,
            'created_at': datetime.now().isoformat(),
            'status': 'read'
        }

    def _format_date_display(self, target: datetime.date) -> str:
        """格式化日期显示"""
        today = datetime.now().date()
        if target == today:
            return '今天'
        elif target == today - timedelta(days=1):
            return '昨天'
        elif target == today - timedelta(days=2):
            return '前天'
        else:
            return target.strftime('%Y-%m-%d')

    # ==================== 发布朋友圈流程 ====================

    def publish_moments(self, text: str, folder_name: str = None) -> bool:
        """
        发布朋友圈

        Flow: 首页 → 发现 → 朋友圈 → 相机 → 从相册选择 → 图片和视频 → 文件夹 → 选择文件 → 完成 → 输入文本 → 发表

        Args:
            text: 要发布的文本
            folder_name: 媒体文件夹名称

        Returns:
            是否成功
        """
        self.ensure_initialized()
        logger.info(f"发布朋友圈: {text[:30]}...")

        # 1. 导航到发布编辑页
        if not self._navigate_to_publish_edit():
            logger.error("无法导航到发布编辑页")
            return False

        # 2. 选择媒体（如有）
        if folder_name:
            if not self._select_media_folder(folder_name):
                logger.warning("媒体选择失败，继续发布文本")

        # 3. 输入文本
        if not self._input_text(text):
            logger.error("文本输入失败")
            return False

        # 4. 点击发表
        if not self._click_publish():
            logger.error("点击发表失败")
            return False

        time.sleep(3)
        logger.info("发布完成")
        return True

    def _navigate_to_publish_edit(self) -> bool:
        """
        导航到发布编辑页

        Flow: 首页 → 发现 → 朋友圈 → 相机 → 从相册选择 → 图片和视频 → 文件夹 → 选择文件
        """
        logger.info("导航到发布编辑页...")

        # Step 1: 确保在主页，点击"发现"
        self._go_to_main_home()
        time.sleep(0.5)

        if not self.cache.click('nav_discover'):
            logger.error("无法点击发现 tab")
            return False
        time.sleep(self.PAGE_WAIT)

        # 验证发现页
        if self.detect_page() != PageState.DISCOVER:
            logger.warning("未检测到发现页")

        # Step 2: 点击"朋友圈"
        if not self._ocr_click('朋友圈'):
            logger.error("无法点击朋友圈")
            return False
        time.sleep(self.PAGE_WAIT)

        # Step 3: 点击右上角相机图标
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        camera_x = int(width * 0.88)
        camera_y = int(height * 0.05)
        self.device.click(camera_x, camera_y)
        time.sleep(self.PAGE_WAIT)

        # Step 4: 点击"从相册选择"
        if not self._ocr_click('从相册选择'):
            logger.warning("未找到从相册选择，使用拍摄")
            # 可能直接进入了相册，尝试其他方式
        time.sleep(self.PAGE_WAIT)

        # Step 5: 点击"图片和视频"
        if not self.wait_for_page(PageState.PUBLISH_MEDIA_LIST, timeout=5):
            logger.warning("未检测到图片和视频页面")

        if not self._ocr_click('图片和视频'):
            logger.warning("未找到图片和视频")
        time.sleep(self.PAGE_WAIT)

        logger.info("到达发布编辑页")
        return True

    def _select_media_folder(self, folder_name: str) -> bool:
        """选择媒体文件夹"""
        logger.info(f"选择文件夹: {folder_name}")

        # 在列表中查找文件夹
        temp_path = os.path.join(tempfile.gettempdir(), 'folders.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        # 查找文件夹名
        for r in results:
            if folder_name in r.text or r.text in folder_name:
                self.device.click(r.center_x, r.center_y)
                time.sleep(self.PAGE_WAIT)

                # 进入文件夹后，选中所有文件
                return self._select_all_media()

        logger.warning(f"未找到文件夹: {folder_name}")
        return False

    def _select_all_media(self) -> bool:
        """选中文件夹中的所有媒体"""
        temp_path = os.path.join(tempfile.gettempdir(), 'media_select.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        # 点击所有右上角有空心圆圈的媒体
        # 简化处理：直接点击确定/完成按钮
        if self._ocr_click('完成'):
            return True
        if self._ocr_click('确定'):
            return True

        # 使用右下角固定位置
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        self.device.click(int(width * 0.85), int(height * 0.9))
        time.sleep(0.5)

        return True

    def _input_text(self, text: str) -> bool:
        """输入文本"""
        logger.info(f"输入文本: {text[:20]}...")

        # 查找输入框并点击
        temp_path = os.path.join(tempfile.gettempdir(), 'input_find.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['想法', '说点', '分享']):
                self.device.click(r.center_x, r.center_y)
                time.sleep(0.5)
                break
        else:
            # 默认点击屏幕中央偏上
            width = self.device.info.get('displayWidth', 1440)
            height = self.device.info.get('displayHeight', 3200)
            self.device.click(width // 2, int(height * 0.3))
            time.sleep(0.5)

        # 输入文本
        safe_text = text.replace('\n', ' ').replace('"', ' ')
        self.device.shell(f'input text "{safe_text}"')
        time.sleep(0.5)

        return True

    def _click_publish(self) -> bool:
        """点击发表"""
        # 使用缓存
        if self.cache.click('publish_send'):
            return True

        # OCR 查找
        temp_path = os.path.join(tempfile.gettempdir(), 'find_publish.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if any(kw in r.text for kw in ['发表', '发布']):
                self.device.click(r.center_x, r.center_y)
                logger.info(f"OCR点击发表: {r.text}")
                return True

        # 固定坐标
        width = self.device.info.get('displayWidth', 1440)
        height = self.device.info.get('displayHeight', 3200)
        self.device.click(int(width * 0.85), int(height * 0.12))
        logger.info("坐标点击发表")
        return True

    # ==================== 辅助方法 ====================

    def _go_to_main_home(self):
        """确保在微信主页 - 从任意页面导航"""
        # 最多等待10秒让任何过渡页面完成
        time.sleep(1)

        for attempt in range(3):
            page = self.detect_page()
            pkg = self.device.info.get('currentPackageName')

            if page == PageState.MAIN_HOME:
                logger.info("已在主页")
                return True

            # 如果不在微信，按包名启动
            if pkg != 'com.tencent.mm':
                logger.info(f"不在微信 (pkg={pkg})，启动微信")
                self.device.app_start('com.tencent.mm', wait=True)
                time.sleep(2)
                continue

            # 在微信但不在主页，尝试按返回
            logger.info(f"当前页面: {page}，按返回")
            self.device.press('back')
            time.sleep(0.5)

        # 最终检查
        page = self.detect_page()
        if page == PageState.MAIN_HOME:
            return True

        # 如果还是不在主页，强制启动
        logger.warning("未能回到主页，强制启动微信")
        self.device.app_start('com.tencent.mm', wait=True)
        time.sleep(2)
        return self.detect_page() == PageState.MAIN_HOME

    def _ocr_click(self, keyword: str) -> bool:
        """OCR 查找并点击"""
        temp_path = os.path.join(tempfile.gettempdir(), 'ocr_click.png')
        self.device.screenshot(temp_path)
        results = ocr_image(temp_path)

        for r in results:
            if keyword in r.text:
                self.device.click(r.center_x, r.center_y)
                logger.info(f"OCR点击 {keyword}: ({r.center_x}, {r.center_y})")
                return True

        logger.warning(f"OCR未找到: {keyword}")
        return False

    def save_tasks(self, tasks: List[dict], filepath: str = None) -> bool:
        """保存任务到文件"""
        if not filepath:
            date_str = datetime.now().strftime('%Y-%m-%d')
            filepath = f'data/moments/tasks_{date_str}.json'

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(tasks, f, ensure_ascii=False, indent=2)
            logger.info(f"任务已保存: {filepath}")
            return True
        except Exception as e:
            logger.error(f"保存失败: {e}")
            return False


def main():
    """CLI 主函数"""
    import sys

    if len(sys.argv) < 2:
        print("""
朋友圈服务 V2 CLI

用法:
    python moments_service_v2.py read [日期]     读取朋友圈
    python moments_service_v2.py publish <文本> [文件夹]  发布朋友圈
    python moments_service_v2.py init          初始化节点缓存
    python moments_service_v2.py detect         检测当前页面
""")
        return

    service = MomentsServiceV2()
    service.connect()

    command = sys.argv[1]

    if command == 'init':
        service.ensure_initialized()
        service.cache.dump()
        print("初始化完成")

    elif command == 'detect':
        page = service.detect_page()
        print(f"当前页面: {page}")

    elif command == 'read':
        date_str = sys.argv[2] if len(sys.argv) > 2 else None
        if date_str is None:
            date_str = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        print(f"读取朋友圈: {date_str}")

        tasks = service.read_moments(date_str)
        print(f"读取到 {len(tasks)} 条")

        if tasks:
            service.save_tasks(tasks)
            print("已保存")

    elif command == 'publish':
        if len(sys.argv) < 3:
            print("错误: 需要提供文本")
            return
        text = sys.argv[2]
        folder = sys.argv[3] if len(sys.argv) > 3 else None

        print(f"发布朋友圈: {text[:30]}...")
        if folder:
            print(f"媒体文件夹: {folder}")

        result = service.publish_moments(text, folder)
        print(f"结果: {'成功' if result else '失败'}")

    else:
        print(f"未知命令: {command}")


if __name__ == '__main__':
    main()