"""
完整流程测试
1. 校准设备
2. 进入朋友圈
3. 截图
4. 发送测试
"""
import sys
sys.path.insert(0, 'D:/MyCode/WeChatTools')

from services.wechat_api import WeChatAPI
from services.device_calibration import calibrate_device
import time

print("=" * 50)
print("微信朋友圈自动化测试")
print("=" * 50)

# 1. 校准
print("\n1. 校准设备...")
data = calibrate_device()
print(f"   屏幕: {data['screen_width']}x{data['screen_height']}")

# 2. 连接并测试
print("\n2. 连接微信 API...")
api = WeChatAPI(auto_calibrate=False)
api.calibration_data = data

if not api.connect():
    print("   连接失败!")
    sys.exit(1)

# 3. 启动微信
print("\n3. 启动微信...")
if not api.launch_wechat():
    print("   启动失败!")
    sys.exit(1)
time.sleep(3)

# 4. 进入朋友圈
print("\n4. 进入朋友圈...")
if api.enter_moments():
    print("   ✓ 进入朋友圈成功")
else:
    print("   ✗ 进入朋友圈失败")
    sys.exit(1)

time.sleep(2)

# 5. 截图
print("\n5. 截图...")
screenshot_path = "D:/MyCode/WeChatTools/test_moments_screen.png"
if api.screenshot(screenshot_path):
    print(f"   ✓ 截图保存: {screenshot_path}")
else:
    print("   ✗ 截图失败")

# 6. 关闭微信
print("\n6. 关闭微信...")
api.close_wechat()

print("\n" + "=" * 50)
print("测试完成!")
print("=" * 50)
