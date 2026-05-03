"""完整测试读取朋友圈"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print("=== 导航到我的朋友圈 ===")

# Step 1: 在主页
page = service.detect_page()
print(f"1. 当前: {page}")

# Step 2: 点击"我"
service.device.click(1258, 3092)
time.sleep(2)
page = service.detect_page()
print(f"2. 点击'我': {page}")

# Step 3: 点击"朋友圈"
service._ocr_click('朋友圈')
time.sleep(2)
page = service.detect_page()
print(f"3. 点击'朋友圈': {page}")

# Step 4: 点击"我的朋友圈"
service._ocr_click('我的朋友圈')
time.sleep(2)
page = service.detect_page()
print(f"4. 点击'我的朋友圈': {page}")

# Step 5: 分析并点击第一条
print("\n=== 点击进入详情页 ===")
temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 找第一组（头像位置）
items = [(r.center_x, r.center_y, r.text) for r in results
         if 300 < r.center_y < 3000 and len(r.text) > 2]
items.sort(key=lambda x: x[1])

print(f"找到 {len(items)} 项")

if items:
    # 分组
    groups = []
    current = []
    prev_y = 0
    for x, y, text in items:
        if not current or y - prev_y < 200:
            current.append((x, y, text))
            prev_y = y
        else:
            groups.append(current)
            current = [(x, y, text)]
            prev_y = y
    if current:
        groups.append(current)

    if groups:
        first = groups[0]
        group_y = int(sum(item[1] for item in first) / len(first))
        print(f"第一组: {len(first)} 项, y≈{group_y}")
        print(f"  内容: {[item[2][:15] for item in first[:3]]}")

        # 点击头像
        service.device.click(150, group_y)
        time.sleep(3)

        # 检查详情页
        temp2 = os.path.join(tempfile.gettempdir(), 'detail.png')
        service.device.screenshot(temp2)
        detail = ocr_image(temp2)

        has_detail = any('详情' in r.text and r.center_y < 300 for r in detail)
        print(f"\n进入详情: {has_detail}")

        if has_detail:
            print("\n=== 详情页 ===")
            for r in sorted(detail, key=lambda x: x.center_y):
                print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

            # 检查图片
            for r in detail:
                text = r.text.strip()
                if '图片' in text or '照片' in text or ('共' in text and '张' in text):
                    print(f"\n图片信息: ({r.center_x}, {r.center_y}): '{text}'")