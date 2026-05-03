"""确保在列表页再读取"""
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

# 如果在详情页，返回
if page == PageState.MOMENT_DETAIL:
    print("在详情页，按返回...")
    service.device.press('back')
    time.sleep(1)
    page = service.detect_page()
    print(f"返回后页面: {page}")

# 如果在相册页，进入我的朋友圈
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
    print(f"进入后页面: {page}")

# 上滑几次
print("\n上滑...")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
for i in range(3):
    service.device.swipe(720, 2400, 720, 800, 0.5)
    time.sleep(0.5)

# 截图确认
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'before_read.png'))
print(f"\n读取前页面: {service.detect_page()}")

# 开始读取
print("\n=== 开始读取 ===")
tasks = service.read_moments(max_count=10)
print(f"\n最终结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"\n{i+1}. [{task.get('time')}]")
    print(f"   {task.get('content', '')[:80]}...")