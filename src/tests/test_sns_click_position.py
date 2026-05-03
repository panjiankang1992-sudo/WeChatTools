"""分析朋友圈列表的点击位置"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 快速导航到我的朋友圈
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(2)
for i in range(5):
    if service.detect_page() == PageState.MAIN_HOME:
        break
    service.device.press('back')
    time.sleep(0.5)

service.device.click(1258, 3092)  # 我
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)

print("=== 朋友圈列表分析 ===\n")

temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 找所有可能的朋友圈条目（y > 300, y < 3000）
items = [r for r in results if 300 < r.center_y < 3000]

# 按 y 分组
items.sort(key=lambda x: x.center_y)
groups = []
current_group = []
prev_y = 0

for r in items:
    if r.center_y - prev_y > 150 or not current_group:
        if current_group:
            groups.append(current_group)
        current_group = [r]
        prev_y = r.center_y
    else:
        current_group.append(r)

if current_group:
    groups.append(current_group)

print(f"发现 {len(groups)} 个分组\n")

# 分析每个分组
for i, group in enumerate(groups):
    y_avg = sum(r.center_y for r in group) / len(group)
    x_min = min(r.center_x for r in group)
    x_max = max(r.center_x for r in group)
    x_avg = sum(r.center_x for r in group) / len(group)

    print(f"第{i+1}组:")
    print(f"  y范围: {int(y_avg)} (min={min(r.center_y for r in group)}, max={max(r.center_y for r in group)})")
    print(f"  x范围: {x_min}-{x_max}")
    print(f"  内容: {[r.text[:20] for r in group[:4]]}")

    # 尝试确定这是账号名还是内容
    # 账号名通常 y < 600，内容 y > 600
    if y_avg < 600:
        print(f"  -> 这可能是账号名/标题区域")
    else:
        print(f"  -> 这可能是内容区域")

# 关键发现：账号名在 y≈1200，内容在 y≈2000+
# 让我找内容区域的中心点

print("\n=== 确定点击位置 ===")
# 找第一个内容组（y > 1000 的组）
content_groups = [g for g in groups if sum(r.center_y for r in g) / len(g) > 1000]

if content_groups:
    first_content = content_groups[0]
    click_x = int(sum(r.center_x for r in first_content) / len(first_content))
    click_y = int(sum(r.center_y for r in first_content) / len(first_content))

    print(f"第一个内容组中心: ({click_x}, {click_y})")
    print(f"内容: {[r.text[:15] for r in first_content[:3]]}")

    # 但点击账号名区域会进入个人资料页
    # 应该尝试点击 **内容区域的左侧空白处** 或者 **内容的中间位置**

    # 之前点击 x=1166 进入了个人资料页
    # 让我尝试点击 x=400-600 范围（内容区域的左边界）

    print("\n尝试方案：")
    print(f"1. 点击内容中心: ({click_x}, {click_y})")
    print(f"2. 点击内容左侧: ({max(400, click_x-200)}, {click_y})")

    # 方案2：点击内容左侧
    print(f"\n执行方案2，点击内容左侧: ({max(400, click_x-200)}, {click_y})")
    service.device.click(max(400, click_x-200), click_y)
    time.sleep(3)

    # 检查是否进入详情页
    page = service.detect_page()
    print(f"页面: {page}")

    temp2 = os.path.join(tempfile.gettempdir(), 'check.png')
    service.device.screenshot(temp2)
    results2 = ocr_image(temp2)

    has_detail = any('详情' in r.text and r.center_y < 300 for r in results2)
    print(f"有详情标题: {has_detail}")

    if has_detail:
        print("\n✅ 成功进入详情页！")
        print("\n详情页OCR:")
        for r in sorted(results2, key=lambda x: x.center_y):
            print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")