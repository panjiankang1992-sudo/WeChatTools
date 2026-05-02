import uiautomator2 as u2
import time

d = u2.connect()
print(f'设备: {d.info["productName"]}')
print(f'SDK: {d.info["sdkInt"]}')

# 先确保在桌面
print('\n按Home键...')
d.press('home')
time.sleep(2)

# 启动微信
print('启动微信...')
d.app_start('com.tencent.mm', wait=True, stop=True)

# 等待UI加载 - 先等5秒
print('等待5秒...')
time.sleep(5)

# 截图1
d.screenshot('D:/MyCode/WeChatTools/w1.png')

# 获取当前应用
curr = d.app_current()
print(f'当前应用: {curr}')

# 获取XML
xml = d.dump_hierarchy()
print(f'XML长度: {len(xml)}')

# 保存XML
with open('D:/MyCode/WeChatTools/w1.xml', 'w', encoding='utf-8') as f:
    f.write(xml)

# 提取有意义的文本
import re
texts = re.findall(r'text="([^"]+)"', xml)
texts = [t for t in texts if t.strip()]
print(f'\n发现文本: {texts[:20]}')

# 再等3秒
print('\n等待3秒...')
time.sleep(3)

# 截图2
d.screenshot('D:/MyCode/WeChatTools/w2.png')

# 尝试用xpath找元素
print('\n尝试xpath...')
try:
    if d.xpath('//*[@text="发现"]').exists:
        print('XPath找到: 发现')
    if d.xpath('//*[@text="朋友圈"]').exists:
        print('XPath找到: 朋友圈')
except Exception as e:
    print(f'XPath错误: {e}')

# 尝试坐标点击底部区域 (发现通常在底部导航)
print('\n尝试点击发现位置...')
# 1440x3200屏幕，底部导航通常在 y > 3000
# 发现应该在左下区域
d.click(200, 3100)
time.sleep(2)
d.screenshot('D:/MyCode/WeChatTools/w3.png')
print('点击后截图')

# 检查点击后的应用状态
curr2 = d.app_current()
print(f'点击后当前应用: {curr2}')
