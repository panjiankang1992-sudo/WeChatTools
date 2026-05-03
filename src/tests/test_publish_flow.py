"""测试发布流程导航 - 使用 node_cache"""
import sys
sys.path.insert(0, 'src')
from services.moments_service import MomentsService
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsService()
service.connect()

print("=== 测试发布流程导航 ===")

# 确保初始化
service.ensure_initialized()
print("\n缓存节点:")
service.cache.dump()

# 1. 导航到发现页
print("\n1. 导航到发现页...")
service.navigator.cache._navigate_to_main()
time.sleep(1)

# 检查截图
temp_path = os.path.join(tempfile.gettempdir(), 'discover_nav.png')
service.device.screenshot(temp_path)
results = ocr_image(temp_path)
discover_items = [r.text for r in results if '朋友圈' in r.text or '视频号' in r.text or r.center_y > 3000]
print(f"发现页 OCR: {discover_items}")

# 2. 点击"发现" tab
print("\n2. 点击发现 tab...")
service.cache.click('nav_discover')
time.sleep(1.5)

# 3. 点击"朋友圈"入口
print("\n3. 点击朋友圈入口...")
service.cache.click('discover_sns_entry')
time.sleep(2)

# 检查朋友圈页面
service.device.screenshot(temp_path)
results = ocr_image(temp_path)
print(f"朋友圈页 OCR: {[r.text for r in results if r.confidence > 0.9][:8]}")

# 4. 点击右上角相机图标
print("\n4. 点击相机图标...")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
camera_x = int(width * 0.88)
camera_y = int(height * 0.05)
print(f"   相机位置: ({camera_x}, {camera_y})")
service.device.click(camera_x, camera_y)
time.sleep(2)

# 检查发布页
service.device.screenshot(temp_path)
results = ocr_image(temp_path)
print(f"发布页 OCR: {[r.text for r in results if r.confidence > 0.9]}")