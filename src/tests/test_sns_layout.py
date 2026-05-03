"""分析朋友圈列表的精确布局"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 导航到朋友圈
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)
for i in range(3):
    if service.detect_page() == PageState.MAIN_HOME:
        break
    service.device.press('back')
    time.sleep(1)

# 点击发现
service.device.click(901, 3092)
time.sleep(2)

# 点击朋友圈
service._ocr_click('朋友圈')
time.sleep(2)

print("=== 朋友圈列表 OCR 分析 ===\n")

# 截图
temp_path = os.path.join(tempfile.gettempdir(), 'sns_list.png')
service.device.screenshot(temp_path)
results = ocr_image(temp_path)

# 按 y 坐标分组，查看垂直分布
print("按 y 坐标排序的所有 OCR 项：")
print("(y 坐标相近的可能是同一个朋友圈条目)")
print()

prev_y = 0
group = []
for r in sorted(results, key=lambda x: x.center_y):
    y = r.center_y
    text = r.text

    # y 相差 > 150 认为换了一个区域
    if y - prev_y > 150 and prev_y > 0:
        print(f"--- 分隔线 (y={prev_y}) ---")
        for item in group:
            print(f"  ({item.center_x}, {item.center_y}): '{item.text[:40]}'")
        print()
        group = []

    group.append(r)
    prev_y = y

# 打印最后一组
if group:
    print(f"--- 最后组 ---")
    for item in group:
        print(f"  ({item.center_x}, {item.center_y}): '{item.text[:40]}'")

print("\n\n=== 分析 ===")
print("如果同一条朋友圈是'左侧图片+右侧文本'布局，")
print("那么左侧图片的 x 应该较小，右侧文本的 x 应该较大")
print()

# 找出可能是左侧元素（x 较小）和右侧元素（x 较大）
left_items = [r for r in results if r.center_x < 400 and r.center_y > 300]
right_items = [r for r in results if r.center_x > 400 and r.center_y > 300]

print(f"左侧元素 (x < 400): {len(left_items)} 个")
for r in left_items[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

print(f"\n右侧元素 (x > 400): {len(right_items)} 个")
for r in right_items[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

print("\n=== 结论 ===")
print("点击整条朋友圈应该点击哪里？")
print("可能是：")
print("1. 点击右侧文本区域（但要点击整条而不是某一行）")
print("2. 点击左侧图片/头像区域")
print("3. 点击中间某个位置")