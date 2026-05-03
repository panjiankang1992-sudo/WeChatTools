"""诊断设备状态"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print("=== 诊断设备状态 ===")

# 检查包名
pkg = service.device.info.get('currentPackageName')
print(f"包名: {pkg}")
print(f"屏幕: {service.device.info.get('displayWidth')}x{service.device.info.get('displayHeight')}")

# 截图
temp = os.path.join(tempfile.gettempdir(), 'device_screen.png')
service.device.screenshot(temp)
results = ocr_image(temp)

print(f"\nOCR识别 ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 尝试强制启动微信
print("\n尝试强制启动微信...")
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)

temp2 = os.path.join(tempfile.gettempdir(), 'after_restart.png')
service.device.screenshot(temp2)
results2 = ocr_image(temp2)

print(f"\n重启后OCR ({len(results2)} 项):")
for r in sorted(results2, key=lambda x: x.center_y)[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 检查页面状态
page = service.detect_page()
print(f"\n页面状态: {page}")