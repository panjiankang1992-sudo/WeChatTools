"""测试滚动"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 检查当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 如果不在朋友圈，返回
if page != PageState.MY_MOMENTS:
    print("不在朋友圈页面，退出")
    exit()

# 截图
print("\n=== 初始状态 ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'scroll_test_0.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'scroll_test_0.png'))
print(f"OCR结果 ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:15]:
    if r.center_x > 300 and r.center_y > 200:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 滚动
print("\n=== 滚动后 ===")
service.device.swipe(720, 2400, 720, 800, 0.5)
time.sleep(1)
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'scroll_test_1.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'scroll_test_1.png'))
print(f"OCR结果 ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:15]:
    if r.center_x > 300 and r.center_y > 200:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 再滚动
print("\n=== 再滚动后 ===")
service.device.swipe(720, 2400, 720, 800, 0.5)
time.sleep(1)
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'scroll_test_2.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'scroll_test_2.png'))
print(f"OCR结果 ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:15]:
    if r.center_x > 300 and r.center_y > 200:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")