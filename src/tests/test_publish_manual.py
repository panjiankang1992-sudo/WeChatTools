"""手动测试发布朋友圈流程"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

def show_page():
    """显示当前页面状态"""
    page = service.detect_page()
    print(f"\n=== 当前页面: {page} ===")

    temp_path = os.path.join(tempfile.gettempdir(), 'debug_page.png')
    service.device.screenshot(temp_path)
    results = ocr_image(temp_path)

    print(f"OCR ({len(results)} 项):")
    for r in sorted(results, key=lambda x: x.center_y)[:20]:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")
    return page

# Step 1: 强制启动微信并等待稳定
print("Step 1: 启动微信")
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)
show_page()

# Step 2: 点击发现 tab
print("\nStep 2: 点击发现 tab")
if service.cache.click('nav_discover'):
    print("使用缓存点击 nav_discover")
else:
    print("缓存未命中，使用 OCR 点击发现")
    service.device.click(901, 3092)  # 从 node_cache 中
time.sleep(2)
show_page()

# Step 3: 点击朋友圈
print("\nStep 3: 点击朋友圈")
if service._ocr_click('朋友圈'):
    print("OCR点击成功")
else:
    print("OCR点击失败")
time.sleep(2)
show_page()

# Step 4: 点击相机图标
print("\nStep 4: 点击相机图标")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
camera_x = int(width * 0.88)
camera_y = int(height * 0.05)
print(f"相机位置: ({camera_x}, {camera_y})")
service.device.click(camera_x, camera_y)
time.sleep(2)
show_page()

# Step 5: 点击"从相册选择"
print("\nStep 5: 点击从相册选择")
if service._ocr_click('从相册选择'):
    print("OCR点击成功")
else:
    print("OCR点击失败，尝试其他方式")
    # 尝试 OCR 点击"拍摄"
    if service._ocr_click('拍摄'):
        print("点击了拍摄")
time.sleep(2)
show_page()

# Step 6: 如果到了媒体选择页，选择一个文件夹
print("\nStep 6: 选择媒体")
if service._ocr_click('图片和视频'):
    print("点击了图片和视频")
time.sleep(2)
show_page()

print("\n=== 手动测试完成 ===")