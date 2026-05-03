import sys
import os
sys.path.insert(0, 'src')
import uiautomator2 as u2
from services.ocr import ocr_image
import tempfile
import time

device = u2.connect()

# 确保在主页
print('1. 确保在主页...')
for i in range(5):
    pkg = device.info.get('currentPackageName')
    print(f'   当前包名: {pkg}')
    if pkg != 'com.tencent.mm':
        device.app_start('com.tencent.mm')
        time.sleep(2)
        break
    device.press('back')
    time.sleep(0.5)

# 点击发现 tab
print('\n2. 点击发现 tab...')
device.click(901, 3092)  # nav_discover
time.sleep(2)

# 截图检查
temp_path = os.path.join(tempfile.gettempdir(), 'discover_page.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f'\n发现页 OCR 识别 ({len(results)} 个元素):')
for r in results:
    if '朋友圈' in r.text or '视频号' in r.text or r.center_y > 3000:
        print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')

# 找到朋友圈入口
for r in results:
    if '朋友圈' in r.text and r.center_y < 2000:
        print(f'\n发现页朋友圈入口: {r.text} @ ({r.center_x}, {r.center_y})')
        break

# 点击朋友圈入口进入朋友圈
print('\n3. 点击朋友圈入口...')
for r in results:
    if '朋友圈' in r.text and r.center_y < 2000:
        device.click(r.center_x, r.center_y)
        break
time.sleep(2)

# 截图检查朋友圈页面
print('\n4. 朋友圈页面 OCR:')
device.screenshot(temp_path)
results = ocr_image(temp_path)
for r in results[:15]:
    print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')