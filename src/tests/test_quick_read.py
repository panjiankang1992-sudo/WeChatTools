"""快速测试读取朋友圈"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time

service = MomentsServiceV2()
service.connect()

print('开始读取...')
tasks = service.read_moments(max_count=3)
print(f'读取结果: {len(tasks)} 条')
for i, t in enumerate(tasks):
    content = t.get('content', '')[:50]
    print(f'{i+1}. {content}...')