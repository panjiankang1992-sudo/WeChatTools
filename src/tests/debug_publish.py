"""测试发布流程每一步"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

def step(msg):
    print(f"\n{'='*50}")
    print(f"STEP: {msg}")
    print('='*50)

def check_page(service):
    page = service.detect_page()
    print(f"当前页面: {page}")
    return page

service = MomentsServiceV2()
service.connect()
service.ensure_initialized()

step("1. 检查初始页面")
page = check_page(service)

step("2. 导航到发布编辑页")
ok = service._navigate_to_publish_edit()
print(f"导航结果: {ok}")

step("3. 检查是否到达发布编辑页")
page = check_page(service)
if page and 'publish' in str(page).lower():
    print("成功到达发布编辑页!")
else:
    # 截图看看当前页面
    temp = os.path.join(tempfile.gettempdir(), 'current_page.png')
    service.device.screenshot(temp)
    results = ocr_image(temp)
    print(f"当前页面OCR ({len(results)} 个元素):")
    for r in results[:20]:
        print(f"  [{r.confidence:.2f}] '{r.text}' @ ({r.center_x}, {r.center_y})")