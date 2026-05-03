import sys, os
sys.path.insert(0, 'src')
import uiautomator2 as u2
import tempfile

device = u2.connect()

print('=== 设备信息 ===')
info = device.info
print(f'设备信息: {info}')

print(f'\n屏幕分辨率: {info.get("displayWidth")} x {info.get("displayHeight")}')
print(f'屏幕密度: {info.get("displayDensity")}')

# 截图检查实际尺寸
temp_path = os.path.join(tempfile.gettempdir(), 'screen.png')
device.screenshot(temp_path)

from PIL import Image
img = Image.open(temp_path)
print(f'截图尺寸: {img.size}')