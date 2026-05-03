"""检查设备和尝试不同的滚动"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

print(f"设备信息: {service.device.info}")
print(f"屏幕尺寸: width={service.device.info.get('displayWidth')}, height={service.device.info.get('displayHeight')}")

# 检查页面
page = service.detect_page()
print(f"当前页面: {page}")

# 尝试用 shell 命令滑动
print("\n=== 用 shell 滑动 ===")
service.device.shell('input swipe 720 2500 720 500 1000')
time.sleep(1.5)

service.device.screenshot(os.path.join(tempfile.gettempdir(), 'after_shell_swipe.png'))
results = ocr_image(os.path.join(tempfile.gettempdir(), 'after_shell_swipe.png'))
print(f"OCR 项数: {len(results)}")
for r in sorted(results, key=lambda x: x.center_y)[:10]:
    if r.center_x > 300 and r.center_y > 200:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 尝试用 screencap 确认屏幕是否变化
print("\n=== 检查屏幕是否真的变了 ===")
import hashlib

def md5(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

service.device.screenshot(os.path.join(tempfile.gettempdir(), 'screen1.png'))
time.sleep(0.5)
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'screen2.png'))

m1 = md5(os.path.join(tempfile.gettempdir(), 'screen1.png'))
m2 = md5(os.path.join(tempfile.gettempdir(), 'screen2.png'))
print(f"连续两张截图 MD5: {m1[:8]}... vs {m2[:8]}... - {'相同(无变化)' if m1 == m2 else '不同'}")

# 滑动后再截一张
service.device.shell('input swipe 720 2500 720 500 1000')
time.sleep(1)
service.device.screenshot(os.path.join(tempfile.gettempdir(), 'screen3.png'))
m3 = md5(os.path.join(tempfile.gettempdir(), 'screen3.png'))
print(f"滑动后 MD5: {m3[:8]}... vs screen1: {'相同(滑动无效)' if m3 == m1 else '不同(滑动有效)'}")