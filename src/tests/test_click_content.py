"""手动点击测试"""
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

# 截图并点击第一条内容
temp = os.path.join(tempfile.gettempdir(), 'click_test.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 找到右侧的内容（x > 400, y < 3000）
content_items = [(r.center_x, r.center_y, r.text) for r in results
                 if r.center_x > 400 and r.center_y < 3000 and len(r.text) > 5]

print(f"找到 {len(content_items)} 条内容")
for i, (x, y, text) in enumerate(content_items[:5]):
    print(f"  {i+1}. '{text}' @ ({x}, {y})")

if content_items:
    # 点击第一条
    x, y, text = content_items[0]
    print(f"\n点击: '{text}' @ ({x}, {y})")
    service.device.click(x, y)
    time.sleep(2)

    # 检查是否进入详情页
    new_page = service.detect_page()
    print(f"点击后页面: {new_page}")

    # 截图看详情
    service.device.screenshot(temp)
    results = ocr_image(temp)
    print(f"详情页 OCR ({len(results)} items):")
    for r in results[:15]:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

    # 按返回
    service.device.press('back')
    time.sleep(1)
    print(f"返回后页面: {service.detect_page()}")