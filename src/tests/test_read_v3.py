"""检查当前页面状态然后读取"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 检查当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 如果不在我的朋友圈页面，尝试导航
if page != PageState.MY_MOMENTS:
    print(f"需要导航到我的朋友圈页面...")

    # 如果在相册页，直接点击"我的朋友圈"
    if page == PageState.ALBUM:
        print("在相册页，点击'我的朋友圈'...")
        # 找到"我的朋友圈"的位置并点击
        temp = os.path.join(tempfile.gettempdir(), 'check.png')
        service.device.screenshot(temp)
        results = ocr_image(temp)
        for r in results:
            if '我的朋友圈' in r.text:
                print(f"点击: '{r.text}' @ ({r.center_x}, {r.center_y})")
                service.device.click(r.center_x, r.center_y)
                time.sleep(2)
                break
        page = service.detect_page()
        print(f"点击后页面: {page}")
    else:
        # 其他页面，尝试导航
        print("调用 read_moments 的导航逻辑...")
        result = service._navigate_to_my_moments_page()
        print(f"导航结果: {result}")
        page = service.detect_page()
        print(f"导航后页面: {page}")

# 截图看内容
temp = os.path.join(tempfile.gettempdir(), 'before_read.png')
service.device.screenshot(temp)
results = ocr_image(temp)
print(f"\n读取前页面 OCR ({len(results)} items):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 开始读取
print("\n=== 开始读取 ===")
tasks = service.read_moments(max_count=10)
print(f"\n最终结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"\n{i+1}. [{task.get('time')}]")
    print(f"   {task.get('content', '')[:80]}...")