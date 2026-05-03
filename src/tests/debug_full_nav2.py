"""完整导航调试 - 检查每步的页面状态"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

def screenshot_ocr(service, label):
    temp = os.path.join(tempfile.gettempdir(), f'step_{label}.png')
    service.device.screenshot(temp)
    results = ocr_image(temp)
    print(f"  [{label}] OCR ({len(results)} items):")
    for r in results[:10]:
        print(f"    [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")
    return results

service = MomentsServiceV2()
service.connect()

print(f"初始页面: {service.detect_page()}")

# Step 1: nav_discover
service.cache.click('nav_discover')
time.sleep(2)
print(f"\nAfter nav_discover: {service.detect_page()}")
screenshot_ocr(service, "after_nav_discover")

# Step 2: click 朋友圈
service._ocr_click('朋友圈')
time.sleep(2)
print(f"\nAfter 朋友圈: {service.detect_page()}")
screenshot_ocr(service, "after_sns")

# Step 3: click camera
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
camera_x = int(width * 0.88)
camera_y = int(height * 0.05)
service.device.click(camera_x, camera_y)
time.sleep(2)
print(f"\nAfter camera: {service.detect_page()}")
screenshot_ocr(service, "after_camera")

# Step 4: click 从相册选择
service._ocr_click('从相册选择')
time.sleep(2)
print(f"\nAfter 从相册选择: {service.detect_page()}")
screenshot_ocr(service, "after_album_select")

# Step 5: click 图片和视频 (if visible)
results = screenshot_ocr(service, "before_media_list")
has_media_list = any('图片和视频' in r.text for r in results)
if has_media_list:
    service._ocr_click('图片和视频')
    time.sleep(2)
    print(f"\nAfter 图片和视频: {service.detect_page()}")
    screenshot_ocr(service, "after_media_list")

# Step 6: click 完成
service._ocr_click('完成')
time.sleep(2)
print(f"\nAfter 完成: {service.detect_page()}")
screenshot_ocr(service, "after_complete")