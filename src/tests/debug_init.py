import sys
sys.path.insert(0, 'src')
from services.node_cache import NodeCache
import time
import os
import tempfile
from services.ocr import ocr_image

cache = NodeCache()
cache.connect()

# 1. 主页 - 导航栏
print('1. 导航到主页...')
cache._navigate_to_main()
time.sleep(1)

# 手动检查截图
temp_path = os.path.join(tempfile.gettempdir(), 'main_check.png')
cache.device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f'\n主页 OCR 识别 ({len(results)} 个元素):')
for r in results:
    if '朋友圈' in r.text or r.center_y > 3000:
        print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')

# 检查是否已有缓存
print(f'\n当前缓存: {list(cache.nodes.keys())}')

# 调用 initialize
print('\n2. 调用 initialize(main)...')
cache.initialize('main')
print(f'\ninitialize 后缓存: {list(cache.nodes.keys())}')

# 保存
cache.save()

# 3. 导航到我页面
print('\n3. 导航到我页面...')
cache._navigate_to_me()
time.sleep(1)

temp_path = os.path.join(tempfile.gettempdir(), 'me_check.png')
cache.device.screenshot(temp_path)
results = ocr_image(temp_path)

print(f'\n我页面 OCR 识别 ({len(results)} 个元素):')
for r in results:
    if '朋友圈' in r.text or r.center_y > 3000:
        print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')

# 4. 初始化我页面
print('\n4. 调用 initialize(me)...')
cache.initialize('me')

# 保存
cache.save()
print('\n最终缓存:')
cache.dump()