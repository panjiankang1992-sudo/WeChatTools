"""详细调试导航流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

print("当前页面:", service.detect_page())

# 点击发现 tab
print("点击发现 tab...")
service.cache.click('nav_discover')
time.sleep(2)

# 检查发现页
print("发现页:", service.detect_page())

# 截图看实际内容
temp = os.path.join(tempfile.gettempdir(), 'discover_page.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR结果 ({len(results)} 个):")
for r in results:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")