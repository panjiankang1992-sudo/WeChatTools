"""验证导航到我的朋友圈 - 修复版"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

def show_page(title="当前"):
    page = service.detect_page()
    print(f"\n=== {title}: {page} ===")
    temp_path = os.path.join(tempfile.gettempdir(), 'debug.png')
    service.device.screenshot(temp_path)
    results = ocr_image(temp_path)
    for r in sorted(results, key=lambda x: x.center_y)[:15]:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")
    return page

# Step 0: 强制启动微信，等待完全加载
print("Step 0: 强制启动微信")
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)

# 多次按返回确保到主页
for i in range(5):
    page = service.detect_page()
    print(f"  检测: {page}")
    if page == PageState.MAIN_HOME:
        print("  已到主页")
        break
    service.device.press('back')
    time.sleep(1)

show_page("启动后")

# Step 1: 点击"我" tab
print("\nStep 1: 点击'我' tab")
service.device.click(1258, 3092)  # nav_me from cache
time.sleep(2)
show_page("点击我后")

# Step 2: 点击"朋友圈"入口
print("\nStep 2: 点击'朋友圈'入口")
service._ocr_click('朋友圈')
time.sleep(2)
show_page("点击朋友圈入口后")

# Step 3: 此时应该在相册页，找"我的朋友圈"
print("\nStep 3: 在相册页找'我的朋友圈'")
page = service.detect_page()
print(f"当前页面: {page}")

if page == PageState.ALBUM:
    print("在相册页，点击'我的朋友圈'")
    if service._ocr_click('我的朋友圈'):
        print("OCR点击成功")
    else:
        print("OCR未找到，尝试点击右上角")
        service.device.click(1100, 600)
    time.sleep(2)
    show_page("点击我的朋友圈后")
elif page == PageState.MY_MOMENTS:
    print("直接到了我的朋友圈页")

# Step 4: 确认在 我的朋友圈
print("\nStep 4: 确认页面")
page = service.detect_page()
print(f"最终页面: {page}")
if page == PageState.MY_MOMENTS:
    print("✅ 成功到达我的朋友圈")
else:
    print("❌ 未到达我的朋友圈")

print("\n=== 测试完成 ===")