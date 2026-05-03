"""详细检查设备状态"""
import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
import os
import tempfile
from services.ocr import ocr_image

device = u2.connect()

print(f"当前包名: {device.info.get('currentPackageName')}")
print(f"屏幕on: {device.info.get('screenOn')}")

# 截图
temp_path = os.path.join(tempfile.gettempdir(), 'debug_screen.png')
device.screenshot(temp_path)

# 分析截图
from PIL import Image
img = Image.open(temp_path)
print(f"截图尺寸: {img.size}")

# 检查是否是全黑或异常
pixels = list(img.getdata())
black_count = sum(1 for p in pixels if all(x < 10 for x in p[:3]))
total_pixels = len(pixels)
print(f"黑色像素比例: {black_count/total_pixels*100:.1f}%")

# OCR
results = ocr_image(temp_path)
print(f"OCR结果 ({len(results)} 个元素):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")