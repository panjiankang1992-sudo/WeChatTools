"""测试点击进入详情页获取完整内容"""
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

# 找第一个朋友圈条目
items = [r for r in results if r.center_y > 800 and r.center_y < 2000]
items.sort(key=lambda x: x.center_y)

if items:
    first_y = items[0].center_y
    first_moment = [r for r in items if abs(r.center_y - first_y) < 300]

    if first_moment:
        avg_y = sum(r.center_y for r in first_moment) // len(first_moment)

        # 点击头像位置（左上角）
        print(f"点击头像位置: (150, {int(avg_y)})")
        service.device.click(150, int(avg_y))
        time.sleep(3)

        # 检查是否进入详情页
        temp2 = os.path.join(tempfile.gettempdir(), 'detail.png')
        service.device.screenshot(temp2)
        detail_results = ocr_image(temp2)

        has_detail = any('详情' in r.text and r.center_y < 300 for r in detail_results)
        print(f"进入详情页: {has_detail}")

        if has_detail:
            print("\n=== 详情页完整 OCR ===")
            for r in sorted(detail_results, key=lambda x: x.center_y):
                print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

            # 检查是否有图片相关信息
            has_photo = any('图片' in r.text or '照片' in r.text or '共' in r.text for r in detail_results)
            print(f"\n是否有图片信息: {has_photo}")

            for r in detail_results:
                text = r.text.strip()
                if '图片' in text or '照片' in text or ('共' in text and '张' in text):
                    print(f"  图片信息: ({r.center_x}, {r.center_y}): '{text}'")

        # 返回列表
        service.device.press('back')
        time.sleep(2)

        # 再试第二条
        print("\n\n=== 测试第二条 ===")

        # 上滑一点再看
        service.device.swipe(720, 2400, 720, 800, 500)
        time.sleep(2)

        temp3 = os.path.join(tempfile.gettempdir(), 'list2.png')
        service.device.screenshot(temp3)
        results3 = ocr_image(temp3)

        items3 = [r for r in results3 if r.center_y > 800 and r.center_y < 2000]
        items3.sort(key=lambda x: x.center_y)

        if items3:
            first_y3 = items3[0].center_y
            first_moment3 = [r for r in items3 if abs(r.center_y - first_y3) < 300]
            avg_y3 = sum(r.center_y for r in first_moment3) // len(first_moment3)

            print(f"点击头像位置: (150, {int(avg_y3)})")
            service.device.click(150, int(avg_y3))
            time.sleep(3)

            temp4 = os.path.join(tempfile.gettempdir(), 'detail2.png')
            service.device.screenshot(temp4)
            detail4 = ocr_image(temp4)

            has_detail4 = any('详情' in r.text and r.center_y < 300 for r in detail4)
            print(f"进入详情页: {has_detail4}")

            if has_detail4:
                print("\n=== 详情页 OCR ===")
                for r in sorted(detail4, key=lambda x: x.center_y):
                    print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")