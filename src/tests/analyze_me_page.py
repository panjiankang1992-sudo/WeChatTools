import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import os
import tempfile
from services.ocr import ocr_image
import time

device = u2.connect()

# 导航到我页面
print("导航到我页面...")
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

# 截图分析完整页面
temp_path = os.path.join(tempfile.gettempdir(), 'me_full.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f"\n我页面完整 OCR ({len(results)} 个元素):")
# 按 Y 坐标排序显示
sorted_results = sorted(results, key=lambda r: r.center_y)
for r in sorted_results[:30]:
    print(f"  Y={r.center_y:4d} [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 查找所有在 Y < 1500 的元素（上方区域）
print("\n\n我页面上方区域 (Y < 1500):")
for r in sorted_results:
    if r.center_y < 1500:
        print(f"  Y={r.center_y:4d} [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")