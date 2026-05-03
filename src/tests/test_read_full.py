"""测试完整读取朋友圈 - 手动控制"""
import sys
sys.path.insert(0, 'src')
from services.moments_service_v2 import MomentsServiceV2, PageState
import time
import os
import tempfile
from services.ocr import ocr_image

service = MomentsServiceV2()
service.connect()

# 假设已经在我的朋友圈页面
page = service.detect_page()
print(f"当前页面: {page}")

# 收集当前屏幕上的朋友圈（不滑动）
print("\n=== 收集当前屏幕上的朋友圈 ===")
temp = os.path.join(tempfile.gettempdir(), 'collect.png')
service.device.screenshot(temp)
results = ocr_image(temp)

# 查找右侧内容（x > 400, y < 3000）
# 需要过滤掉太短的文字和明显的非内容项
content_items = []
for r in results:
    if r.center_x > 400 and r.center_y < 3000 and len(r.text) > 3:
        # 过滤掉明显的非内容项
        if r.text not in ['KB/s', '100', '00']:
            content_items.append(r)

print(f"找到 {len(content_items)} 条内容")
tasks = []
for r in content_items[:10]:  # 只处理前10条
    print(f"\n点击: '{r.text[:30]}...' @ ({r.center_x}, {r.center_y})")
    service.device.click(r.center_x, r.center_y)
    time.sleep(1.5)

    # 检查是否进入详情页
    detail_page = service.detect_page()
    print(f"  页面: {detail_page}")

    if detail_page == PageState.MOMENT_DETAIL:
        # 截图获取详情
        service.device.screenshot(temp)
        detail_results = ocr_image(temp)

        # 提取文本内容
        texts = [d.text for d in detail_results]
        content = ' '.join(texts)

        # 提取时间（查找"昨天"或"今天"）
        time_str = None
        for d in detail_results:
            if '昨天' in d.text or '今天' in d.text:
                time_str = d.text
                break

        task = {
            'content': content,
            'time': time_str,
            'raw_texts': texts
        }
        tasks.append(task)
        print(f"  解析成功: {content[:50]}...")

        # 返回
        service.device.press('back')
        time.sleep(1)
    else:
        print(f"  未进入详情页")

print(f"\n=== 共收集 {len(tasks)} 条任务 ===")
for i, task in enumerate(tasks):
    print(f"{i+1}. [{task['time']}] {task['content'][:50]}...")