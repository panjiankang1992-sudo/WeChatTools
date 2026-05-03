"""检查导航栏"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)

temp = os.path.join(tempfile.gettempdir(), 'check_nav.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 查找导航栏
nav_items = ['微信', '通讯录', '发现', '我']
print("导航栏检查 (y > 3000):")
for r in results:
    if r.center_y > 3000:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

print("\n包含'微信'的所有项:")
for r in results:
    if '微信' in r.text:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")