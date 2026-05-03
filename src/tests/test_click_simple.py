"""最简单的读取测试 - 直接点击右侧内容区域"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 上滑几次让内容显示出来
print("上滑...")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)

for i in range(3):
    service.device.swipe(720, 2400, 720, 800, 0.5)
    time.sleep(0.5)

# 截图分析
temp = os.path.join(tempfile.gettempdir(), 'screen.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"屏幕 OCR ({len(results)} items):")
for r in results:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 找到右侧内容的中心位置
# 右侧内容通常在 x > 400, y 在 500-2000 之间
right_content = [r for r in results if r.center_x > 400 and 400 < r.center_y < 2000]
if right_content:
    # 取 y 最小的（最上面的）
    right_content.sort(key=lambda r: r.center_y)
    first = right_content[0]
    print(f"\n点击第一个内容: '{first.text}' @ ({first.center_x}, {first.center_y})")
    service.device.click(first.center_x, first.center_y)
    time.sleep(2)

    # 检查是否进入详情页
    service.device.screenshot(temp)
    results2 = ocr_image(temp)
    has_detail = any('详情' in r.text and r.center_y < 300 for r in results2)
    print(f"是否进入详情页: {has_detail}")

    if has_detail:
        print("详情页内容:")
        for r in results2[:15]:
            print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")