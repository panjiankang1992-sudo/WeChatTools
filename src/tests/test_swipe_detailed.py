"""深度测试滑动 - 检查滑动前后对比"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print(f"当前页面: {service.detect_page()}")

# 滑动前截图
print("\n=== 滑动前 ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'before_swipe.png'))
results_before = ocr_image(os.path.join(tempfile.gettempdir(), 'before_swipe.png'))
print("右侧内容 (x > 400, y > 400):")
content_before = []
for r in sorted(results_before, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        content_before.append(r)
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:40]}'")

# 滑动
print("\n执行上滑...")
service.device.shell('input swipe 720 2500 720 500 1000')
time.sleep(2)  # 等待动画完成

# 滑动后截图
print("\n=== 滑动后 ===")
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'after_swipe.png'))
results_after = ocr_image(os.path.join(tempfile.gettempdir(), 'after_swipe.png'))
print("右侧内容 (x > 400, y > 400):")
content_after = []
for r in sorted(results_after, key=lambda x: x.center_y):
    if r.center_x > 400 and r.center_y > 400:
        content_after.append(r)
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:40]}'")

# 对比
print("\n=== 变化分析 ===")
texts_before = set(r.text for r in content_before)
texts_after = set(r.text for r in content_after)

new_texts = texts_after - texts_before
removed_texts = texts_before - texts_after

print(f"新增文字: {new_texts if new_texts else '无'}")
print(f"消失文字: {removed_texts if removed_texts else '无'}")

# 检查位置变化
print("\n位置变化:")
for i, (b, a) in enumerate(zip(content_before, content_after)):
    if b.text != a.text or abs(b.center_y - a.center_y) > 50:
        print(f"  {i}: ({b.center_x}, {b.center_y}) -> ({a.center_x}, {a.center_y}): '{b.text[:20]}' -> '{a.text[:20]}'")