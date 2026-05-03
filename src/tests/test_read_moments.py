"""测试 read_moments() 函数"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time

# 确保微信启动
service = MomentsServiceV2()
service.connect()
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)

print("=== 测试读取朋友圈 ===")
print(f"当前页面: {service.detect_page()}")

# 读取昨天的朋友圈
tasks = service.read_moments(date_str='2026-05-02')
print(f"\n读取结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks[:5]):
    print(f"  {i+1}. {task.get('content', '')[:50]}...")