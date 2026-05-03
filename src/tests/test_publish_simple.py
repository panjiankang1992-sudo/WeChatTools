"""测试发布朋友圈"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
from services.ocr import ocr_image
import time
import os
import tempfile

service = MomentsServiceV2()
service.connect()

# 检查当前页面
page = service.detect_page()
print(f"当前页面: {page}")

# 测试发布（无媒体，纯文本）
print("\n=== 测试发布朋友圈 ===")
result = service.publish_moments(
    text="测试发布朋友圈 - 来自自动化工具",
    folder_name=None  # 不选媒体
)

print(f"\n发布结果: {'成功' if result else '失败'}")

# 检查最终页面状态
time.sleep(2)
final_page = service.detect_page()
print(f"最终页面: {final_page}")