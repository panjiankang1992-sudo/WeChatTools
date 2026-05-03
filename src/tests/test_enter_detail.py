"""重新同步设备状态并进入我的朋友圈"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print("=== Step 0: 确保在微信 ===")
# 检查包名
pkg = service.device.info.get('currentPackageName')
print(f"当前包名: {pkg}")

if pkg != 'com.tencent.mm':
    print("启动微信...")
    service.device.app_start('com.tencent.mm', wait=True)
    time.sleep(3)

# 按返回直到到主页
for i in range(5):
    page = service.detect_page()
    print(f"  {i}: {page}")
    if page == PageState.MAIN_HOME:
        print("  到达主页")
        break
    service.device.press('back')
    time.sleep(0.5)

print("\n=== Step 1: 进入我的朋友圈 ===")

# 点击"我"
service.device.click(1258, 3092)
time.sleep(2)
page = service.detect_page()
print(f"点击'我'后: {page}")

# 点击"朋友圈"
service._ocr_click('朋友圈')
time.sleep(2)
page = service.detect_page()
print(f"点击'朋友圈'后: {page}")

# 点击"我的朋友圈"
service._ocr_click('我的朋友圈')
time.sleep(2)
page = service.detect_page()
print(f"点击'我的朋友圈'后: {page}")

# 确认在列表页
temp = os.path.join(tempfile.gettempdir(), 'my_sns_list.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"\n列表页OCR ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

print("\n=== Step 2: 点击进入详情 ===")
# 找第一个朋友圈条目的中心位置
# 根据之前的分析，朋友圈内容通常在 y=1000-3000 范围
items = [r for r in results if 800 < r.center_y < 3000 and r.center_x > 400]

if items:
    # 按 y 分组
    items.sort(key=lambda x: x.center_y)
    first_y = items[0].center_y

    # 取 y 在 first_y ± 150 范围内的所有项
    first_group = [r for r in items if abs(r.center_y - first_y) < 200]

    click_x = sum(r.center_x for r in first_group) // len(first_group)
    click_y = sum(r.center_y for r in first_group) // len(first_group)
    click_x = max(click_x, 600)  # 确保在右侧

    print(f"点击位置: ({click_x}, {click_y})")
    print(f"点击内容: {[r.text[:20] for r in first_group[:3]]}")

    service.device.click(click_x, click_y)
    time.sleep(3)

    # 检查是否进入详情页
    temp2 = os.path.join(tempfile.gettempdir(), 'detail_check.png')
    service.device.screenshot(temp2)
    results2 = ocr_image(temp2)

    has_detail = any('详情' in r.text and r.center_y < 300 for r in results2)
    print(f"\n进入详情页: {has_detail}")

    if has_detail:
        print("\n=== 详情页内容 ===")
        for r in sorted(results2, key=lambda x: x.center_y):
            print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")
    else:
        print("\n未能进入详情页，当前页面:")
        for r in sorted(results2, key=lambda x: x.center_y)[:15]:
            print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")