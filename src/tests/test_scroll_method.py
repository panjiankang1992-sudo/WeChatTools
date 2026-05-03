"""测试不同的滚动方法"""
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

if page != PageState.MY_MOMENTS:
    print("不在朋友圈页面")
    exit()

print("\n=== 测试方法1: 使用 device.swipe (当前) ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method1_before.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method1_before.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动前第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")

service.device.swipe(720, 2400, 720, 800, 0.5)
time.sleep(1)

service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method1_after.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method1_after.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动后第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")

print("\n=== 测试方法2: 使用 shell 命令直接滑动 ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method2_before.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method2_before.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动前第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")

# 使用 shell input swipe 命令
service.device.shell('input swipe 720 2400 720 800 500')
time.sleep(1)

service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method2_after.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method2_after.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动后第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")

print("\n=== 测试方法3: 按住拖动 ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method3_before.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method3_before.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动前第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")

# 使用 shell input drag
service.device.shell('input swipe 720 2000 720 1000 300')
time.sleep(1)

service.device.screenshot(os.path.join(tempfile.gettempdir(), 'method3_after.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'method3_after.png'))
top_item = None
for r in sorted(results, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        top_item = r
        break
print(f"滚动后第一个内容: ({top_item.center_x}, {top_item.center_y}): '{top_item.text[:30]}'")