"""
完整流程测试 - 延迟 OCR 导入
"""
import sys
import time
sys.path.insert(0, 'D:/MyCode/WeChatTools')

print("=" * 50)
print("微信朋友圈自动化测试")
print("=" * 50)

# 1. 导入核心模块（不触发 OCR）
print('\n1. 导入核心模块...')
from services.device_calibration import calibrate_device
print('   ✓ device_calibration')

from services.wechat_api import WeChatAPI
print('   ✓ wechat_api')

# 2. 校准
print('\n2. 校准设备...')
data = calibrate_device()
print(f'   屏幕: {data["screen_width"]}x{data["screen_height"]}')
print(f'   导航栏: {data["nav_tabs"]}')
print(f'   朋友圈入口: {data["sns_entry"]}')

# 3. 创建 API 实例
print('\n3. 连接微信 API...')
api = WeChatAPI(auto_calibrate=False)
api.calibration_data = data

if not api.connect():
    print('   ✗ 连接失败!')
    sys.exit(1)
print('   ✓ 连接成功')

# 4. 启动微信
print('\n4. 启动微信...')
if not api.launch_wechat():
    print('   ✗ 启动失败!')
    sys.exit(1)
print('   ✓ 启动成功')
time.sleep(3)

# 5. 进入朋友圈
print('\n5. 进入朋友圈...')
if not api.enter_moments():
    print('   ✗ 进入失败!')
    sys.exit(1)
print('   ✓ 进入成功')
time.sleep(2)

# 6. 截图
print('\n6. 截图保存...')
screenshot_path = 'D:/MyCode/WeChatTools/moments_test.png'
if api.screenshot(screenshot_path):
    print(f'   ✓ 截图已保存: {screenshot_path}')
else:
    print('   ✗ 截图失败')

# 7. 关闭微信
print('\n7. 关闭微信...')
api.close_wechat()
print('   ✓ 关闭成功')

# 8. OCR 测试（延迟到需要时）
print('\n8. 延迟加载 OCR...')
try:
    from services.ocr import ocr_image
    results = ocr_image(screenshot_path)
    print(f'   OCR 识别到 {len(results)} 个元素')
except Exception as e:
    print(f'   OCR 暂时不可用: {e}')

print('\n' + '=' * 50)
print('测试完成!')
print('=' * 50)
