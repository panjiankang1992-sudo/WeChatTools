"""分析详情页的OCR结果，理解布局"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 导航到我的朋友圈
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)
for i in range(3):
    if service.detect_page() == PageState.MAIN_HOME:
        break
    service.device.press('back')
    time.sleep(1)

# 我 -> 朋友圈 -> 我的朋友圈
service.device.click(1258, 3092)
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)

# 点击第一条进入详情
print("=== 截图并分析详情页布局 ===\n")
temp_path = os.path.join(tempfile.gettempdir(), 'detail_page.png')
service.device.screenshot(temp_path)
results = ocr_image(temp_path)

# 按 y 坐标排序显示
print("按 y 坐标排序的所有OCR项：")
for r in sorted(results, key=lambda x: x.center_y):
    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

# 分析区域
print("\n=== 区域分析 ===")
# 标题栏区域 y < 250
header = [r for r in results if r.center_y < 250]
print(f"\n标题栏区域 (y < 250): {len(header)} 项")
for r in header:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")

# 作者区域 y 250-550
author_area = [r for r in results if 250 < r.center_y < 550]
print(f"\n作者区域 (250 < y < 550): {len(author_area)} 项")
for r in author_area:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")

# 内容区域 y 550-2000
content_area = [r for r in results if 550 < r.center_y < 2000]
print(f"\n内容区域 (550 < y < 2000): {len(content_area)} 项")
for r in content_area:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")

# 操作栏区域 y > 2500
action_area = [r for r in results if r.center_y > 2500]
print(f"\n操作栏区域 (y > 2500): {len(action_area)} 项")
for r in action_area:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")

# 找出账号名
print("\n=== 账号名分析 ===")
# 账号名通常在左侧，y在300-500之间
left_items = [r for r in results if 300 < r.center_y < 500 and r.center_x < 400]
print(f"左侧 300<y<500, x<400: {left_items}")

# 右侧的账号相关信息
right_account = [r for r in results if 300 < r.center_y < 500 and r.center_x > 400]
print(f"右侧 300<y<500, x>400: {right_account}")

# 时间信息
print("\n=== 时间分析 ===")
for r in results:
    text = r.text
    if any(kw in text for kw in ['昨天', '今天', '年', '月', '日', '时', '分']):
        print(f"  ({r.center_x}, {r.center_y}): '{r.text}'")