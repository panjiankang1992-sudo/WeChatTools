"""简单测试 - 确保微信启动后检查主页"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

print(f"连接后包名: {service.device.info.get('currentPackageName')}")

# 强制启动微信
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)

print(f"启动后包名: {service.device.info.get('currentPackageName')}")

# 检查页面
page = service.detect_page()
print(f"当前页面: {page}")

# 截图看实际内容
temp = os.path.join(tempfile.gettempdir(), 'after_start.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results[:20]:
    if r.center_y > 3000 or '微信' in r.text or '通讯录' in r.text or '发现' in r.text or '我' in r.text:
        print(f"  *** [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
    else:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")