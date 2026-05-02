import uiautomator2 as u2
import time

d = u2.connect()

print('=== 测试1: 检查设备状态 ===')
print(f'设备信息: {d.info}')

print('\n=== 测试2: 强制停止微信 ===')
d.app_stop('com.tencent.mm')
time.sleep(2)

print('\n=== 测试3: 启动微信并等待更长时间 ===')
d.app_start('com.tencent.mm', wait=True, stop=True)

# 等待10秒让微信完全加载
print('等待10秒...')
time.sleep(10)

# 检查当前activity
curr = d.app_current()
print(f'当前activity: {curr}')

# 截图
d.screenshot('D:/MyCode/WeChatTools/long_wait.png')

# 按返回键取消任何可能覆盖的弹窗
print('\n按返回键...')
d.press('back')
time.sleep(1)
d.press('back')
time.sleep(1)

# 再截图
d.screenshot('D:/MyCode/WeChatTools/after_back.png')

# 检查是否解锁了UI
xml = d.dump_hierarchy()
texts_in_xml = []
import re
for match in re.finditer(r'text="([^"]+)"', xml):
    t = match.group(1).strip()
    if t and len(t) > 1:
        texts_in_xml.append(t)

print(f'\nXML中的文本: {texts_in_xml[:30]}')

# 尝试查找所有可点击元素
print('\n查找可点击元素...')
clickable = []
for elem in d.iter(className='android.widget.TextView'):
    try:
        if elem.exists() and elem.text:
            clickable.append(elem.text)
    except:
        pass

print(f'可点击文本元素: {clickable[:20]}')

# 尝试查找所有ImageView (图标按钮)
print('\n查找ImageView...')
image_count = 0
for elem in d.iter(className='android.widget.ImageView'):
    try:
        if elem.exists():
            image_count += 1
    except:
        pass
print(f'ImageView数量: {image_count}')
