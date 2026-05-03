import sys
sys.path.insert(0, 'src')
from services.node_cache import NodeCache
import time

cache = NodeCache()
cache.connect()

# 1. 主页 - 导航栏
print('1. 初始化主页...')
cache._navigate_to_main()
time.sleep(1)
cache.initialize('main')

# 2. 点击"我" tab 初始化我页面
print('\n2. 初始化我页面...')
cache.device.click(1257, 3093)  # nav_me
time.sleep(1.5)
cache.initialize('me')

# 保存
cache.save()
print('\n最终缓存:')
cache.dump()