"""重置设备到微信主页"""
import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
import os
import tempfile
from services.ocr import ocr_image

device = u2.connect()

print(f"当前包名: {device.info.get('currentPackageName')}")

# 多次按返回，确保回到主页
for i in range(10):
    device.press('back')
    time.sleep(0.5)
    page_name = device.info.get('currentPackageName')
    print(f"Back {i+1}: {page_name}")
    if page_name == 'com.tencent.mm':
        # 检查是否在主页
        temp = os.path.join(tempfile.gettempdir(), f'check_{i}.png')
        device.screenshot(temp)
        results = ocr_image(temp)
        nav_count = sum(1 for r in results if r.center_y > 3000 and r.text in ['微信', '通讯录', '发现', '我'])
        print(f"  导航项数量: {nav_count}")
        if nav_count >= 3:
            print("  找到主页!")
            break

# 最终检查
print("\n=== 最终状态 ===")
temp = os.path.join(tempfile.gettempdir(), 'final.png')
device.screenshot(temp)
results = ocr_image(temp)
print(f"OCR ({len(results)} items):")
for r in results:
    if r.center_y > 3000 or '微信' in r.text or '通讯录' in r.text or '发现' in r.text or '我' in r.text:
        print(f"  *** [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")