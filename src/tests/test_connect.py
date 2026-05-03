"""测试 connect() 是否正确启动微信"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2

service = MomentsServiceV2()
print("调用 connect()...")
service.connect()

print(f"当前包名: {service.device.info.get('currentPackageName')}")

print("调用 ensure_initialized()...")
service.ensure_initialized()

print(f"当前包名: {service.device.info.get('currentPackageName')}")

print("检测页面...")
page = service.detect_page()
print(f"当前页面: {page}")