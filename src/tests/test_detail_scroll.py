"""查看详情页完整内容"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 导航到详情页
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)
service.device.click(1258, 3092)
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)
service.device.click(150, 1032)  # 点击头像
time.sleep(3)

print("=== 详情页初始 ===")
temp = os.path.join(tempfile.gettempdir(), 'detail1.png')
service.device.screenshot(temp)
results = ocr_image(temp)

for r in sorted(results, key=lambda x: x.center_y):
    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

# 下滑看更多
print("\n=== 下滑 ===")
service.device.swipe(720, 2400, 720, 800, 500)
time.sleep(2)

temp2 = os.path.join(tempfile.gettempdir(), 'detail2.png')
service.device.screenshot(temp2)
results2 = ocr_image(temp2)

print("\n=== 下滑后 ===")
for r in sorted(results2, key=lambda x: x.center_y):
    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

# 再下滑
print("\n=== 再次下滑 ===")
service.device.swipe(720, 2400, 720, 800, 500)
time.sleep(2)

temp3 = os.path.join(tempfile.gettempdir(), 'detail3.png')
service.device.screenshot(temp3)
results3 = ocr_image(temp3)

for r in sorted(results3, key=lambda x: x.center_y):
    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")