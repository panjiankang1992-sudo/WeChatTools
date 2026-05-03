"""测试缓存加载"""
import sys
sys.path.insert(0, 'src')
import os

# 检查工作目录
print(f"当前目录: {os.getcwd()}")

# 检查缓存文件
cache_file = 'data/node_cache.json'
print(f"缓存文件存在: {os.path.exists(cache_file)}")

# 测试加载
from services.node_cache import NodeCache
cache = NodeCache()
print(f"加载前节点数: {len(cache.nodes)}")
ok = cache.load()
print(f"加载结果: {ok}")
print(f"加载后节点数: {len(cache.nodes)}")
print(f"is_initialized: {cache.is_initialized()}")

# 测试获取 nav_discover
pos = cache.get('nav_discover')
print(f"nav_discover 位置: {pos}")