"""
完整流程测试 - 不依赖 OCR
"""
import sys
sys.path.insert(0, 'D:/MyCode/WeChatTools')

# 测试基本导入
print('测试模块导入...')

from services.device_calibration import calibrate_device
print('✓ device_calibration')

from services.wechat_api import WeChatAPI
print('✓ wechat_api')

# 尝试不加载OCR，直接测试设备连接
print('\n测试设备连接...')
api = WeChatAPI(auto_calibrate=False)
if api.connect():
    print('✓ 设备连接成功')

    # 校准
    print('\n校准设备...')
    data = api.calibration_data = calibrate_device()
    print(f'屏幕: {data["screen_width"]}x{data["screen_height"]}')
    print('✓ 校准完成')

    # 启动微信
    print('\n启动微信...')
    if api.launch_wechat():
        print('✓ 微信已启动')

        # 进入朋友圈
        print('\n进入朋友圈...')
        if api.enter_moments():
            print('✓ 进入朋友圈成功')

            # 截图
            print('\n截图...')
            api.screenshot('D:/MyCode/WeChatTools/test_moments.png')
            print('✓ 截图完成')

        else:
            print('✗ 进入朋友圈失败')
    else:
        print('✗ 启动微信失败')

    api.close_wechat()
    print('\n✓ 流程测试完成')
else:
    print('✗ 设备连接失败')
