"""测试点击进入详情页"""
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

service.device.click(1258, 3092)
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)

print("=== 列表页分析 ===")
temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 按 y 坐标分组（每200px一组）
items = sorted(results, key=lambda x: x.center_y)
groups = []
current = []
prev_y = 0

for r in items:
    if r.center_y - prev_y > 200 or not current:
        if current:
            groups.append(current)
        current = [r]
        prev_y = r.center_y
    else:
        current.append(r)
if current:
    groups.append(current)

print(f"发现 {len(groups)} 个朋友圈条目")
for i, group in enumerate(groups):
    y_avg = sum(r.center_y for r in group) / len(group)
    x_avg = sum(r.center_x for r in group) / len(group)
    texts = [r.text[:15] for r in group[:3]]
    print(f"\n第{i+1}组 @ y≈{int(y_avg)}:")
    print(f"  中心: ({int(x_avg)}, {int(y_avg)})")
    print(f"  内容: {texts}")

# 点击第一个组的中心位置
if groups:
    first = groups[0]
    click_x = sum(r.center_x for r in first) // len(first)
    click_y = sum(r.center_y for r in first) // len(first)
    # 确保点击的是右侧内容区域
    click_x = max(click_x, 600)

    print(f"\n点击: ({click_x}, {click_y})")
    service.device.click(click_x, click_y)
    time.sleep(2)

    print("\n=== 点击后页面 ===")
    page = service.detect_page()
    print(f"页面: {page}")

    temp2 = os.path.join(tempfile.gettempdir(), 'after_click.png')
    service.device.screenshot(temp2)
    results2 = ocr_image(temp2)

    # 检查是否有"详情"标题
    has_detail = any('详情' in r.text and r.center_y < 300 for r in results2)
    print(f"有详情标题: {has_detail}")

    if has_detail:
        print("\n成功进入详情页！")
        print("按 y 排序:")
        for r in sorted(results2, key=lambda x: x.center_y)[:20]:
            print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")
    else:
        print("\n未能进入详情页")
        print("当前OCR:")
        for r in sorted(results2, key=lambda x: x.center_y)[:15]:
            print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")