"""确保在列表页再读取"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 检查当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 如果在详情页，返回
if page == PageState.MOMENT_DETAIL:
    print("在详情页，按返回...")
    service.device.press('back')
    time.sleep(1)
    page = service.detect_page()
    print(f"返回后页面: {page}")

# 如果在相册页，进入我的朋友圈
if page == PageState.ALBUM:
    print("在相册页，点击'我的朋友圈'...")
    temp = os.path.join(tempfile.gettempdir(), 'check.png')
    service.device.screenshot(temp)
    results = ocr_image(temp)
    for r in results:
        if '我的朋友圈' in r.text:
            service.device.click(r.center_x, r.center_y)
            time.sleep(2)
            break
    page = service.detect_page()
    print(f"进入后页面: {page}")

# 上滑几次
print("\n上滑...")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
for i in range(3):
    service.device.swipe(720, 2400, 720, 800, 0.5)
    time.sleep(0.5)

# 截图确认
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'before_read.png'))
print(f"\n读取前页面: {service.detect_page()}")

# 手动测试读取流程 - 修复：返回后滚动
print("\n=== 手动测试读取 (修复版) ===")
for i in range(5):
    print(f"\n--- 第 {i+1} 次迭代 ---")

    # 截图
    temp_path = os.path.join(tempfile.gettempdir(), f'manual_{i}.png')
    service.device.screenshot(temp_path)
    results = ocr_image(temp_path)

    # 找右侧内容区
    content_candidates = []
    for r in results:
        if r.center_x > 400 and 400 < r.center_y < 2500 and len(r.text) > 3:
            if r.text not in ['KB/s', '100', '00']:
                content_candidates.append(r)

    if not content_candidates:
        print(f"未找到内容项，上滑")
        service._scroll_up()
        time.sleep(1)
        continue

    # 按 y 排序，取最上面的
    content_candidates.sort(key=lambda r: r.center_y)
    first_item = content_candidates[0]

    print(f"点击: '{first_item.text[:30]}' @ ({first_item.center_x}, {first_item.center_y})")

    # 点击
    service.device.click(first_item.center_x, first_item.center_y)
    time.sleep(2)

    # 检查是否进入详情页
    temp_detail = os.path.join(tempfile.gettempdir(), f'manual_detail_{i}.png')
    service.device.screenshot(temp_detail)
    detail_results = ocr_image(temp_detail)

    has_detail = any('详情' in r.text and r.center_y < 300 for r in detail_results)
    print(f"进入详情页: {has_detail}")

    if has_detail:
        # 解析
        task = service._parse_moment_detail_fast()
        print(f"内容: {task.get('content', '')[:60]}...")
        print(f"时间: {task.get('time')}")
        print(f"作者: {task.get('author')}")

        # 返回列表后滚动到下一条
        service.device.press('back')
        time.sleep(1)
        service._scroll_up()  # 修复：返回后先滚动
        time.sleep(0.5)
    else:
        # 显示详情页内容
        texts = [r.text for r in detail_results[:10]]
        print(f"详情页内容: {texts}")

        service.device.press('back')
        time.sleep(1)
        service._scroll_up()
        time.sleep(0.5)

    print(f"当前页面: {service.detect_page()}")