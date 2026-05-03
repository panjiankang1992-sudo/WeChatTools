"""调试 - 强制回到微信主页再正确导航"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

print(f"初始页面: {service.detect_page()}")

# 先回到主页
print("\n=== 回到主页 ===")
for i in range(5):
    service.device.press('back')
    time.sleep(0.5)
    page = service.detect_page()
    print(f"  Back {i+1}: {page}")
    if page == PageState.MAIN_HOME:
        break

time.sleep(1)
print(f"\n最终页面: {service.detect_page()}")

# 截图
temp = os.path.join(tempfile.gettempdir(), 'main_home.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")