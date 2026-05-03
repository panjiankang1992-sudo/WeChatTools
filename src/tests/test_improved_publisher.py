"""测试改进版发布器"""
import sys
sys.path.insert(0, 'src')
from services.improved_publisher import ImprovedPublisher
import uiautomator2 as u2
import os
import tempfile
import time

print('=== 测试改进版发布器 ===')

device = u2.connect()
print(f"设备: {device.info.get('productName')}")

publisher = ImprovedPublisher(device)
print(f"校准数据: {publisher.calibration}")

# 先打开微信
print("\n打开微信...")
device.app_start('com.tencent.mm')
time.sleep(3)

# 刷新节点
publisher.finder.refresh()
print(f"\n节点数量: {len(publisher.finder._nodes)}")

# 打印有 text 或 id 的节点
print("\n有意义节点:")
for node in publisher.finder._nodes:
    if node.text or node.resource_id:
        if node.clickable:
            print(f"  [CLICKABLE] id={node.resource_id.split('/')[-1] if node.resource_id else ''}, text={node.text[:20]}")

# 检查是否在微信内
print("\n检查是否在微信:")
wechat_nodes = [n for n in publisher.finder._nodes if 'tencent.mm' in n.resource_id]
print(f"微信相关节点: {len(wechat_nodes)}")