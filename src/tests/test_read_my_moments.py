"""测试读取我的朋友圈 - 假设已经在我的朋友圈页面"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 不重新导航，假设已经在我的朋友圈页面
# 先检测当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 截图检查
temp = os.path.join(tempfile.gettempdir(), 'my_moments.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results[:25]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 读取朋友圈
print("\n=== 读取朋友圈内容 ===")
# 读取今天的内容
tasks = service.read_moments(date_str='2026-05-03')
print(f"读取结果: {len(tasks)} 条")
for i, task in enumerate(tasks[:5]):
    print(f"  {i+1}. {task.get('content', '')[:50]}...")