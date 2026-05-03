"""简化测试 - 只读取当前页面内容"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

page = service.detect_page()
print(f"当前页面: {page}")

# 截图
temp = os.path.join(tempfile.gettempdir(), 'my_moments_check.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items)")

# 查找日期和内容
print("\n日期相关:")
for r in results:
    if '今天' in r.text or '昨天' in r.text or '月' in r.text or '日' in r.text:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

print("\n右侧内容列表 (x > 400):")
for r in results:
    if r.center_x > 400 and r.center_y < 3000:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 读取今天的
print("\n=== 尝试读取今天的内容 ===")
# 收集当前屏幕上的朋友圈
tasks = service._collect_moments_by_date('2026-05-03')
print(f"收集到 {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"  {i+1}. {task.get('content', '')[:50]}...")