"""简单测试 - 只检查页面和尝试读取"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 截图检查
temp = os.path.join(tempfile.gettempdir(), 'status.png')
service.device.screenshot(temp)
results = ocr_image(temp)

print(f"页面: {service.detect_page()}")
print(f"\nOCR ({len(results)} items):")
for r in results:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")