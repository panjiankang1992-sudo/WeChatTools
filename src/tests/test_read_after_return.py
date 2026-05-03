"""返回到列表页再测试读取"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 先返回到列表页
print("按返回键回到列表页...")
service.device.press('back')
time.sleep(1)

page = service.detect_page()
print(f"当前页面: {page}")

# 如果还在详情页，继续返回
while page == PageState.MOMENT_DETAIL:
    service.device.press('back')
    time.sleep(1)
    page = service.detect_page()
    print(f"返回后: {page}")

# 现在应该是列表页了，开始读取
print("\n=== 开始读取 ===")
# 读取最多10条
tasks = service.read_moments(max_count=10)
print(f"\n最终结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"\n{i+1}. [{task.get('time')}] {task.get('author')}")
    print(f"   {task.get('content', '')[:80]}...")