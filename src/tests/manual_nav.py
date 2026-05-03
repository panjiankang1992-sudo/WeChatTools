"""手动导航到我的朋友圈列表"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 检查当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 截图看实际内容
temp = os.path.join(tempfile.gettempdir(), 'current.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 如果有"我的朋友圈"，点击它
print("\n尝试点击'我的朋友圈'...")
if service._ocr_click('我的朋友圈'):
    print("点击成功")
    time.sleep(2)
    page = service.detect_page()
    print(f"现在页面: {page}")

    # 截图
    service.device.screenshot(temp)
    results = ocr_image(temp)
    print(f"新页面 OCR ({len(results)} items):")
    for r in results[:15]:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
else:
    print("未找到'我的朋友圈'")