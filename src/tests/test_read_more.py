"""增加日志后的读取测试"""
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

# 如果在相册页，先进入我的朋友圈
if page == PageState.ALBUM:
    print("在相册页，点击'我的朋友圈'...")
    temp = os.path.join(tempfile.gettempdir(), 'check.png')
    service.device.screenshot(temp)
    results = ocr_image(temp)
    for r in results:
        if '我的朋友圈' in r.text:
            service.device.click(r.center_x, r.center_y)
            time.sleep(2)
            break
    page = service.detect_page()
    print(f"点击后页面: {page}")

# 上滑几次
print("\n上滑...")
for i in range(3):
    service.device.swipe(720, 2400, 720, 800, 0.5)
    time.sleep(0.5)

# 开始读取，增加 max_count
print("\n=== 开始读取 (max_count=20) ===")
tasks = service.read_moments(max_count=20)
print(f"\n最终结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"\n{i+1}. [{task.get('time')}]")
    print(f"   {task.get('content', '')[:100]}...")