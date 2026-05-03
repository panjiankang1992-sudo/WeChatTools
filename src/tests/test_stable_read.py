"""稳定测试读取朋友圈"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print("=== Step 1: 确保在微信 ===")
# 检查包名
pkg = service.device.info.get('currentPackageName')
print(f"当前包名: {pkg}")

if pkg != 'com.tencent.mm':
    print("启动微信...")
    service.device.app_start('com.tencent.mm', wait=True)
    time.sleep(3)

# 等待到主页
for i in range(5):
    page = service.detect_page()
    print(f"  {i}: {page}")
    if page == PageState.MAIN_HOME:
        print("  到达主页")
        break
    service.device.press('back')
    time.sleep(0.5)

print("\n=== Step 2: 导航到我的朋友圈 ===")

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

print("\n=== Step 3: 分析并点击 ===")
temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 找第一组（y 最小的）
items = [(r.center_x, r.center_y, r.text) for r in results
         if 300 < r.center_y < 3000 and len(r.text) > 2]
items.sort(key=lambda x: x[1])

print(f"找到 {len(items)} 个OCR项")

if items:
    # 分组
    groups = []
    current_group = []
    prev_y = 0

    for x, y, text in items:
        if not current_group:
            current_group = [(x, y, text)]
            prev_y = y
        elif y - prev_y < 200:
            current_group.append((x, y, text))
        else:
            groups.append(current_group)
            current_group = [(x, y, text)]
            prev_y = y
    if current_group:
        groups.append(current_group)

    print(f"分成 {len(groups)} 组")

    if groups:
        first_group = groups[0]
        group_y = int(sum(item[1] for item in first_group) / len(first_group))

        print(f"第一组: {len(first_group)} 项, y≈{group_y}")
        print(f"  内容: {[item[2][:20] for item in first_group[:3]]}")

        # 点击头像
        click_x = 150
        click_y = group_y
        print(f"\n点击头像: ({click_x}, {click_y})")
        service.device.click(click_x, click_y)
        time.sleep(3)

        # 检查
        temp2 = os.path.join(tempfile.gettempdir(), 'detail.png')
        service.device.screenshot(temp2)
        detail_results = ocr_image(temp2)

        has_detail = any('详情' in r.text and r.center_y < 300 for r in detail_results)
        print(f"进入详情页: {has_detail}")

        if has_detail:
            print("\n=== 详情页 ===")
            for r in sorted(detail_results, key=lambda x: x.center_y):
                print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")