import sys, os
sys.path.insert(0, 'src')
import uiautomator2 as u2
from services.ocr import ocr_image
import tempfile
import time

device = u2.connect()

print('=== 导航到微信主页 ===')

# 尝试按返回直到到主页
print('1. 按返回键回到主页...')
for i in range(10):
    before = device.info.get('currentPackageName')
    device.press('back')
    time.sleep(0.8)
    after = device.info.get('currentPackageName')
    print(f'   按返回 [{i+1}] 包名: {before} -> {after}')
    if before != 'com.tencent.mm':
        break
    if after != before:
        continue
    # 如果包名没变，可能已经在最上层了
    break

time.sleep(1)

# 截图检查
temp_path = os.path.join(tempfile.gettempdir(), 'home_check.png')
device.screenshot(temp_path)

results = ocr_image(temp_path)
print(f'\n2. OCR 识别 ({len(results)} 个元素):')
for r in results:
    print(f'   [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')

# 关键字
keywords = ['微信', '通讯录', '发现', '我']
print('\n3. 关键字匹配:')
for kw in keywords:
    for r in results:
        if kw in r.text:
            print(f'   找到 {kw}: {r.text}')
            break
    else:
        print(f'   未找到 {kw}')