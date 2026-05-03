"""手动测试发布朋友圈流程 - 先确保在主页面"""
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

# Step 0: 先返回主页 - 按多次返回直到到主页
print("Step 0: 返回主页")
for i in range(5):
    page = service.detect_page()
    print(f"  当前: {page}")
    if page == PageState.MAIN_HOME:
        print("  已在主页")
        break
    service.device.press('back')
    time.sleep(1)

show_page()

# Step 1: 点击发现 tab
print("\nStep 1: 点击发现 tab")
service.device.click(901, 3092)  # 从 node_cache 中
time.sleep(2)
show_page()

# Step 2: 点击朋友圈
print("\nStep 2: 点击朋友圈")
if service._ocr_click('朋友圈'):
    print("OCR点击成功")
else:
    print("OCR点击失败")
time.sleep(2)
show_page()

# Step 3: 点击右上角相机
print("\nStep 3: 点击相机图标")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
camera_x = int(width * 0.88)
camera_y = int(height * 0.05)
print(f"相机位置: ({camera_x}, {camera_y})")
service.device.click(camera_x, camera_y)
time.sleep(2)
show_page()

# Step 4: 选择发布方式
print("\nStep 4: 选择发布方式")
# 尝试从相册选择
if service._ocr_click('从相册选择'):
    print("选择从相册选择")
elif service._ocr_click('拍摄'):
    print("选择拍摄")
else:
    print("未找到选项，尝试直接点击屏幕中心偏上")
    service.device.click(width // 2, int(height * 0.3))
time.sleep(2)
show_page()

print("\n=== 手动测试完成 ===")