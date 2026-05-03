"""尝试不同位置点击进入详情"""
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
print("导航中...")
service.device.app_start('com.tencent.mm', wait=True)
time.sleep(3)
service.device.click(1258, 3092)  # 我
time.sleep(2)
service._ocr_click('朋友圈')
time.sleep(2)
service._ocr_click('我的朋友圈')
time.sleep(2)
time.sleep(1)

# 截图分析
temp = os.path.join(tempfile.gettempdir(), 'list.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 找朋友圈条目
# 账号名 "横扇盛泽百事通" 在 x=600-1300, y≈1200
# 内容应该在账号名下方，y ≈ 1400-2500

print("列表页分析:")
print("找到的可能的朋友圈内容:")

# 找 y > 1000 的项目
items = [r for r in results if r.center_y > 1000 and r.center_y < 3000]
items.sort(key=lambda x: x.center_y)

# 找第一个条目（y 最小的）
if items:
    first_y = items[0].center_y
    print(f"第一个条目 y≈{int(first_y)}")

    # 找 y 在 first_y + 300 范围内的所有项（同一朋友圈条目）
    first_moment = [r for r in items if r.center_y < first_y + 400]

    print(f"第一个条目包含 {len(first_moment)} 个OCR项")
    for r in first_moment:
        print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

    # 尝试点击这个条目的中间位置
    if first_moment:
        avg_x = sum(r.center_x for r in first_moment) // len(first_moment)
        avg_y = sum(r.center_y for r in first_moment) // len(first_moment)

        print(f"\n尝试点击条目中心: ({avg_x}, {avg_y})")
        service.device.click(avg_x, avg_y)
        time.sleep(3)

        # 检查
        temp2 = os.path.join(tempfile.gettempdir(), 'check.png')
        service.device.screenshot(temp2)
        results2 = ocr_image(temp2)

        has_detail = any('详情' in r.text and r.center_y < 300 for r in results2)
        print(f"进入详情: {has_detail}")

        if not has_detail:
            # 尝试点击更左侧（头像位置）
            print("\n尝试点击更左侧（头像）: (150, {avg_y})")
            service.device.click(150, avg_y)
            time.sleep(3)

            temp3 = os.path.join(tempfile.gettempdir(), 'check2.png')
            service.device.screenshot(temp3)
            results3 = ocr_image(temp3)

            has_detail2 = any('详情' in r.text and r.center_y < 300 for r in results3)
            print(f"进入详情: {has_detail2}")

            if has_detail2:
                print("\n✅ 通过头像进入详情页！")
                for r in sorted(results3, key=lambda x: x.center_y):
                    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")
        else:
            print("\n✅ 进入详情页！")
            for r in sorted(results2, key=lambda x: x.center_y):
                print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:40]}'")