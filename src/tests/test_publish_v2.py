"""测试发布流程 - 确保微信已启动"""
import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
from services.moments_service_v2 import MomentsServiceV2

# 确保微信启动
device = u2.connect()
device.app_start('com.tencent.mm')
time.sleep(3)

# 创建服务
service = MomentsServiceV2()
service.connect()

print('=== 测试纯文字发布 ===')
result = service.publish_moments('自动化测试 V4 - 纯文字发布')
print(f'发布结果: {result}')