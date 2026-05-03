"""测试完整导航到发布编辑页"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2
import time

service = MomentsServiceV2()
service.connect()

print(f"初始页面: {service.detect_page()}")

# 手动执行导航流程
service._go_to_main_home()
print(f"After _go_to_main_home: {service.detect_page()}")

service.cache.click('nav_discover')
time.sleep(2)
print(f"After click nav_discover: {service.detect_page()}")

# 检查朋友圈
if service._ocr_click('朋友圈'):
    print("点击朋友圈成功")
    time.sleep(2)
    print(f"After click 朋友圈: {service.detect_page()}")
else:
    print("点击朋友圈失败")

# 检查右上角相机
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
camera_x = int(width * 0.88)
camera_y = int(height * 0.05)
print(f"点击相机图标: ({camera_x}, {camera_y})")
service.device.click(camera_x, camera_y)
time.sleep(2)
print(f"After click camera: {service.detect_page()}")

# 检查从相册选择
if service._ocr_click('从相册选择'):
    print("点击从相册选择成功")
else:
    print("点击从相册选择失败")