import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
import os
import tempfile
from services.ocr import ocr_image

device = u2.connect()
print(f"当前包名: {device.info.get('currentPackageName')}")

# 启动微信
device.app_start('com.tencent.mm')
time.sleep(3)
print(f"启动后包名: {device.info.get('currentPackageName')}")

# 检查当前页面
temp_path = os.path.join(tempfile.gettempdir(), 'check.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)
print(f"当前页面 OCR ({len(results)} 个元素):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")