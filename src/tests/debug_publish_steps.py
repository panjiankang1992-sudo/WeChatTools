"""逐步调试发布流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

print(f"当前页面: {service.detect_page()}")

# Step 1: _go_to_main_home
print("\n=== Step 1: _go_to_main_home ===")
service._go_to_main_home()
print(f"After go_to_main_home: {service.detect_page()}")

# Step 2: click nav_discover
print("\n=== Step 2: Click nav_discover ===")
service.cache.click('nav_discover')
time.sleep(2)
page = service.detect_page()
print(f"After click nav_discover: {page}")

# 截图看看实际内容
temp = os.path.join(tempfile.gettempdir(), 'after_discover_click.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR结果 ({len(results)} 个):")
for r in results:
    if '朋友圈' in r.text or '发现' in r.text or '扫一扫' in r.text:
        print(f"  *** [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
    else:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")