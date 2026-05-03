"""调试读取流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 调用 navigate_to_my_moments_page
print("调用 navigate_to_my_moments_page...")
result = service._navigate_to_my_moments_page()
print(f"导航结果: {result}")

# 截图检查
temp = os.path.join(tempfile.gettempdir(), 'after_nav.png')
service.device.screenshot(temp)
results = ocr_image(temp)

print(f"\n截图OCR ({len(results)} 项):")
for r in sorted(results, key=lambda x: x.center_y)[:15]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 检查页面状态
page = service.detect_page()
print(f"\n页面状态: {page}")

# 分析分组
print("\n=== 分组分析 ===")
items = [(r.center_x, r.center_y, r.text) for r in results
         if 300 < r.center_y < 3000 and len(r.text) > 2]
items.sort(key=lambda x: x[1])

print(f"总项数: {len(items)}")

# 分组
groups = []
current = []
prev_y = 0
for x, y, text in items:
    if not current or y - prev_y < 200:
        current.append((x, y, text))
        prev_y = y
    else:
        groups.append(current)
        current = [(x, y, text)]
        prev_y = y
if current:
    groups.append(current)

print(f"分组数: {len(groups)}")

if groups:
    first = groups[0]
    min_y = min(item[1] for item in first)
    print(f"第一组: {len(first)} 项")
    print(f"  min_y: {min_y}")
    print(f"  内容: {[item[2][:15] for item in first[:3]]}")
    print(f"  点击位置: (150, {int(min_y)})")