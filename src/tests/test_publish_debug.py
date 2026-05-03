"""详细调试发布流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2

print("1. 创建服务...")
service = MomentsServiceV2()

print("2. 调用 connect()...")
service.connect()

print("3. 调用 detect_page()...")
page = service.detect_page()
print(f"   当前页面: {page}")

print("4. 调用 publish_moments()...")
result = service.publish_moments('自动化测试 V6')
print(f"5. 发布结果: {result}")