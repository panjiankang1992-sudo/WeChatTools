"""分析列表页布局"""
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
time.sleep(3)
service.device.click(1258, 3092)
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)

# 截图分析
temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

print("=== 列表页完整OCR (按y排序) ===")
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_y > 100 and r.center_y < 3100:
        print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")

# 分析：找朋友圈条目
# 账号名通常在 x=600-1300, y=1100-1400
# 头像通常在 x=50-150, y与账号名相同
print("\n=== 找朋友圈条目 ===")
account_items = [r for r in results
                 if 500 < r.center_x < 1400 and 1000 < r.center_y < 1500 and len(r.text) > 3]

print(f"\n账号名候选 ({len(account_items)} 项):")
for r in sorted(account_items, key=lambda x: x.center_y):
    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:30]}'")

# 尝试点击第一条的头像位置
if account_items:
    first_y = account_items[0].center_y
    print(f"\n第一条y≈{int(first_y)}")
    print(f"头像位置: (150, {int(first_y)})")

    # 点击头像
    print(f"\n点击头像...")
    service.device.click(150, int(first_y))
    time.sleep(3)

    # 检查
    temp2 = os.path.join(tempfile.gettempdir(), 'check.png')
    service.device.screenshot(temp2)
    detail = ocr_image(temp2)

    has_detail = any('详情' in r.text and r.center_y < 300 for r in detail)
    print(f"进入详情: {has_detail}")

    if has_detail:
        print("\n=== 详情页 ===")
        for r in sorted(detail, key=lambda x: x.center_y):
            print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")