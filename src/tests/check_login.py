"""测试重新登录微信"""
import sys
sys.path.insert(0, 'src')
import uiautomator2 as u2
import time
import os
import tempfile
from services.ocr import ocr_image

device = u2.connect()

print("=== 检查当前状态 ===")

# 截图检查当前页面
temp_path = os.path.join(tempfile.gettempdir(), 'current_page.png')
device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f"当前页面 OCR ({len(results)} 个元素):")
for r in results[:15]:
    print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")

# 检查是否有登录相关元素
has_login = any('登录' in r.text or '密码' in r.text for r in results)
print(f"\n登录页面: {has_login}")

if has_login:
    print("\n微信已登出，需要重新登录")
    print("建议：手动登录后重新运行测试")