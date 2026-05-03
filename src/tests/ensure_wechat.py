"""确保微信启动并等待就绪"""
import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
import os
import tempfile
from services.ocr import ocr_image

device = u2.connect()

def ensure_wechat():
    """确保微信在前台"""
    current = device.info.get('currentPackageName')
    print(f"当前包名: {current}")

    if current != 'com.tencent.mm':
        print("启动微信...")
        device.app_start('com.tencent.mm', wait=True)
        time.sleep(3)

        # 验证
        current = device.info.get('currentPackageName')
        print(f"启动后包名: {current}")

    # 等待 UI 就绪 - 尝试多次
    for i in range(5):
        time.sleep(1)
        temp_path = os.path.join(tempfile.gettempdir(), 'check.png')
        device.screenshot(temp_path)
        results = ocr_image(temp_path)
        texts = [r.text for r in results]

        # 检查是否有微信内容
        if any('微信' in t and t != '微信' for t in texts):  # '微信' alone might be status bar
            print(f"UI就绪 (尝试 {i+1}/5)")
            return True
        print(f"等待UI就绪... (尝试 {i+1}/5)")
    return False

ensure_wechat()

# 最终检查
print(f"\n最终包名: {device.info.get('currentPackageName')}")
temp_path = os.path.join(tempfile.gettempdir(), 'final.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)
print(f"OCR结果 ({len(results)} 个元素):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")