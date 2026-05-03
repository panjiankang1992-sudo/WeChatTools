"""测试简化后的读取流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time

service = MomentsServiceV2()
service.connect()

print("=== 测试简化读取 ===")
# 读取最多10条
tasks = service.read_moments(max_count=10)
print(f"\n最终结果: {len(tasks)} 条任务")
for i, task in enumerate(tasks):
    print(f"\n{i+1}. [{task.get('time')}] {task.get('author')}")
    print(f"   {task.get('content', '')[:80]}...")