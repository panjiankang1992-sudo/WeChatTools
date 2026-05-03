"""手动进入详情页并截图"""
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

# 直接用缓存的节点
print("点击'我'")
service.device.click(1258, 3092)
time.sleep(2)

print("点击'朋友圈'")
service._ocr_click('朋友圈')
time.sleep(2)

print("点击'我的朋友圈'")
service._ocr_click('我的朋友圈')
time.sleep(2)

# 等待页面稳定
time.sleep(1)

# 截图保存列表页
list_path = os.path.join(tempfile.gettempdir(), 'list_before.png')
service.device.screenshot(list_path)

# 分析列表页找点击位置
results = ocr_image(list_path)

# 找第一个朋友圈条目（通常 y 在 1000-1500）
# 账号名 "横扇盛泽百事通" 应该在 x=600-1300
print("\n列表页OCR (y > 800):")
items = [r for r in results if r.center_y > 800 and r.center_y < 2000]
for r in sorted(items, key=lambda x: x.center_y)[:10]:
    print(f"  ({r.center_x}, {r.center_y}): '{r.text[:30]}'")

# 点击内容区域（避免点击账号名）
# 账号名在 x=600-1300, y≈1200
# 尝试点击 x=400, y=1500（内容区域左侧）
print("\n尝试点击 (400, 1500)...")
service.device.click(400, 1500)
time.sleep(3)

# 检查是否进入详情页
detail_path = os.path.join(tempfile.gettempdir(), 'detail_check.png')
service.device.screenshot(detail_path)
detail_results = ocr_image(detail_path)

has_detail = any('详情' in r.text and r.center_y < 300 for r in detail_results)
print(f"\n进入详情页: {has_detail}")

if has_detail:
    print("\n=== 详情页OCR (完整) ===")
    for r in sorted(detail_results, key=lambda x: x.center_y):
        print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")

    # 保存截图
    print(f"\n截图已保存:")
    print(f"  列表页: {list_path}")
    print(f"  详情页: {detail_path}")
else:
    print("\n未能进入详情页")
    print("\n当前页面OCR:")
    for r in sorted(detail_results, key=lambda x: x.center_y)[:15]:
        print(f"  ({r.center_x:4d}, {r.center_y:4d}): '{r.text[:50]}'")