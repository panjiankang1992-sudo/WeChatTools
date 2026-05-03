"""测试发布流程 - 确保从干净的微信主页开始"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time

# 确保微信启动
service = MomentsServiceV2()
service.connect()
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)

# 验证主页
print(f"当前页面: {service.detect_page()}")

# 发布
print("\n=== 测试纯文字发布 ===")
result = service.publish_moments('自动化测试 V7 - 纯文字发布')
print(f"发布结果: {result}")