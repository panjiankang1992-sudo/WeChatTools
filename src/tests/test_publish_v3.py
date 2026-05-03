"""测试发布流程 - 简化版（不手动启动微信）"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2

# 直接创建服务，让 connect() 启动微信
service = MomentsServiceV2()
service.connect()

print('=== 测试纯文字发布 ===')
result = service.publish_moments('自动化测试 V5 - 纯文字发布')
print(f'发布结果: {result}')