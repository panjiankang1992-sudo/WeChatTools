import sys
sys.path.insert(0, 'src')
from services.node_cache import NodeCache
import time
import os
import tempfile
from services.ocr import ocr_image

cache = NodeCache()
cache.connect()

# 导航到主页
cache._navigate_to_main()
time.sleep(0.5)

# 点击"我" tab
print('点击我 tab...')
cache.device.click(1257, 3093)
time.sleep(2)

# 截图看看"我"页面
temp_path = os.path.join(tempfile.gettempdir(), 'me_page.png')
cache.device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f'我页面 OCR 识别 ({len(results)} 个元素):')
for r in results:
    print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')