"""查看我的朋友圈有多少条"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 导航到我的朋友圈
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)
for i in range(3):
    if service.detect_page() == PageState.MAIN_HOME:
        break
    service.device.press('back')
    time.sleep(1)

# 我 -> 朋友圈
service.device.click(1258, 3092)
time.sleep(2)

# 相册 -> 我的朋友圈
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)

print("=== 我的朋友圈页面分析 ===\n")

# 初始状态
def analyze_page(label):
    print(f"\n--- {label} ---")
    temp_path = os.path.join(tempfile.gettempdir(), f'sns_{label}.png')
    service.device.screenshot(temp_path)
    results = ocr_image(temp_path)

    # 按 y 坐标分组（每200px一组）
    items = [(r.center_x, r.center_y, r.text) for r in results]
    items.sort(key=lambda x: x[1])

    # 分组显示
    prev_y = 0
    group_id = 0
    for x, y, text in items:
        if y - prev_y > 200 or prev_y == 0:
            if prev_y > 0:
                group_id += 1
            print(f"\n第{group_id+1}组 (y≈{int(y/100)*100}):")
            prev_y = y
        print(f"  ({x}, {y}): {text[:40]}")

    return results

initial = analyze_page("初始")

# 尝试下滑（向下滚动，看下面的内容）
print("\n\n=== 下滑查看更早的内容 ===")
service.device.swipe(720, 2400, 720, 800, 500)
time.sleep(2)
analyze_page("下滑后")

# 再下滑
print("\n\n=== 再下滑 ===")
service.device.swipe(720, 2400, 720, 800, 500)
time.sleep(2)
analyze_page("再下滑后")

# 上滑（向上滚动，看更新的内容）
print("\n\n=== 上滑查看更新的内容 ===")
service.device.swipe(720, 800, 720, 2400, 500)
time.sleep(2)
analyze_page("上滑后")

print("\n\n=== 分析结论 ===")
print("如果只有1条朋友圈，说明账号发布内容较少")
print("如果有多年朋友圈，应该能看到不同日期的内容")