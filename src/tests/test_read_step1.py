"""测试读取朋友圈流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

# 确保微信启动
service = MomentsServiceV2()
service.connect()
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)

print(f"当前页面: {service.detect_page()}")

print("\n=== 步骤1: 点击'我' ===")
service.cache.click('nav_me')
time.sleep(2)
print(f"当前页面: {service.detect_page()}")

# 截图检查
temp = os.path.join(tempfile.gettempdir(), 'me_page.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")