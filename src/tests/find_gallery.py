import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import os
import tempfile
from services.ocr import ocr_image
import time

device = u2.connect()

# 在"我"页面识别"相册"位置
print("在'我'页面识别相册入口...")

# 导航到我页面
for i in range(5):
    pkg = device.info.get('currentPackageName')
    if pkg != 'com.tencent.mm':
        device.app_start('com.tencent.mm')
        time.sleep(2)
        break
    device.press('back')
    time.sleep(0.5)

# 点击"我" tab
device.click(1258, 3092)
time.sleep(1.5)

# 截图
temp_path = os.path.join(tempfile.gettempdir(), 'me_page_gallery.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f"我页面 OCR 识别 ({len(results)} 个元素):")
for r in results:
    if '相册' in r.text or '朋友圈' in r.text or '收藏' in r.text:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")