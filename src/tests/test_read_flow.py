"""测试完整读取朋友圈流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

def screenshot_check(service, label):
    temp = os.path.join(tempfile.gettempdir(), f'read_{label}.png')
    service.device.screenshot(temp)
    results = ocr_image(temp)
    print(f"\n=== {label} ===")
    print(f"页面: {service.detect_page()}")
    print(f"OCR ({len(results)} items):")
    for r in results[:20]:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
    return results

# 确保微信启动
service = MomentsServiceV2()
service.connect()
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)

screenshot_check(service, "1-微信主页")

# Step 1: 点击"我"
print("\n\n>>> 点击'我'")
service.cache.click('nav_me')
time.sleep(2)
screenshot_check(service, "2-我页面")

# Step 2: 点击"朋友圈"（在"我"页面中的入口）
print("\n\n>>> 点击'朋友圈'入口")
service._ocr_click('朋友圈')
time.sleep(2)
screenshot_check(service, "3-朋友圈列表")

# Step 3: 点击右上角"我的朋友圈"
print("\n\n>>> 点击'我的朋友圈'")
if service._ocr_click('我的朋友圈'):
    time.sleep(2)
    screenshot_check(service, "4-我的朋友圈")
else:
    # 如果没有"我的朋友圈"，可能已经在我的朋友圈页面
    print("未找到'我的朋友圈'，检查当前页面")
    # 尝试点击右上角（我的朋友圈入口通常在右上角）
    width = service.device.info.get('displayWidth', 1440)
    height = service.device.info.get('displayHeight', 3200)
    # 右上角区域
    service.device.click(int(width * 0.85), int(height * 0.08))
    time.sleep(2)
    screenshot_check(service, "4-右上角点击后")