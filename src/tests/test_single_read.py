"""直接测试read_moments"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import logging

# 设置详细日志
logging.basicConfig(level=logging.INFO)

service = MomentsServiceV2()
service.connect()

print("开始测试 read_moments(max_count=1)...")
tasks = service.read_moments(max_count=1)
print(f"结果: {len(tasks)} 条")
for t in tasks:
    print(f"  author: {t.get('author')}")
    print(f"  time: {t.get('time')}")
    print(f"  content: {t.get('content', '')[:50]}...")