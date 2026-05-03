"""完整测试发布朋友圈"""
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
    for r in sorted(results, key=lambda x: x.center_y)[:12]:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")
    return page

# 完整发布流程
print("=== 完整发布流程测试 ===")

# Step 0: 启动微信并回到主页
print("\n[Step 0] 启动微信")
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)
for i in range(3):
    page = service.detect_page()
    if page == PageState.MAIN_HOME:
        break
    service.device.press('back')
    time.sleep(1)
show_page()

# Step 1: 发现 -> 朋友圈
print("\n[Step 1] 发现 -> 朋友圈")
service.device.click(901, 3092)  # nav_discover
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
show_page()

# Step 2: 点击相机
print("\n[Step 2] 点击相机")
width = service.device.info.get('displayWidth', 1440)
height = service.device.info.get('displayHeight', 3200)
service.device.click(int(width * 0.88), int(height * 0.05))
time.sleep(2)
show_page()

# Step 3: 从相册选择
print("\n[Step 3] 从相册选择")
service._ocr_click('从相册选择')
time.sleep(2)
show_page()

# Step 4: 选择"图片和视频"文件夹
print("\n[Step 4] 选择图片和视频文件夹")
if service._ocr_click('图片和视频'):
    print("点击图片和视频成功")
time.sleep(2)
show_page()

# Step 5: 选择一个媒体文件夹（微信）
print("\n[Step 5] 选择微信文件夹")
if service._ocr_click('微信'):
    print("点击微信文件夹成功")
time.sleep(2)
show_page()

# Step 6: 选择第一个媒体（点击勾选）
print("\n[Step 6] 选择第一个媒体")
temp = os.path.join(tempfile.gettempdir(), 'select_media.png')
service.device.screenshot(temp)
results = ocr_image(temp)
for r in results:
    # 查找可能的媒体项（通常左侧有勾选框）
    if r.center_y > 400 and r.center_y < 2000 and r.center_x < 300:
        print(f"选择媒体: ({r.center_x}, {r.center_y}) '{r.text}'")
        service.device.click(r.center_x, r.center_y)
        time.sleep(1)
        break

# Step 7: 点击完成/确定
print("\n[Step 7] 点击完成")
service._ocr_click('完成')
time.sleep(2)
show_page()

# Step 8: 输入文本
print("\n[Step 8] 输入文本")
# 查找文本输入框
temp = os.path.join(tempfile.gettempdir(), 'find_input.png')
service.device.screenshot(temp)
results = ocr_image(temp)
for r in results:
    if any(kw in r.text for kw in ['想法', '说点', '分享']):
        print(f"点击输入框: ({r.center_x}, {r.center_y})")
        service.device.click(r.center_x, r.center_y)
        time.sleep(1)
        break

# 输入文本
test_text = "测试发布朋友圈 - 自动化工具"
service.device.shell(f'input text "{test_text}"')
time.sleep(1)

# Step 9: 点击发表
print("\n[Step 9] 点击发表")
show_page()
service._ocr_click('发表')
time.sleep(3)

# 最终状态
final_page = service.detect_page()
print(f"\n=== 最终页面: {final_page} ===")
print("发布测试完成！")