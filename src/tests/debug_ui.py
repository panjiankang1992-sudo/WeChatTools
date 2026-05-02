import uiautomator2 as u2
import time

d = u2.connect()

# 先按home回到桌面
print('按Home键...')
d.press('home')
time.sleep(2)

# 启动微信
print('启动微信...')
d.app_start('com.tencent.mm', wait=True, stop=True)

# 分阶段等待
print('等待5秒...')
time.sleep(5)

# 检查前台窗口
front_pkg = d.app_current().get('packageName')
print(f'前台包名: {front_pkg}')

# 截图
d.screenshot('D:/MyCode/WeChatTools/wechat_screen.png')

print('等待额外3秒...')
time.sleep(3)

# 再截图
d.screenshot('D:/MyCode/WeChatTools/wechat_screen2.png')

# 获取UI
xml = d.dump_hierarchy()
print(f'XML长度: {len(xml)}')

# 查找有文本的节点
lines = xml.split('\n')
text_nodes = []
for l in lines:
    if 'text=' in l:
        idx = l.find('text=')
        if idx >= 0:
            rest = l[idx+6:]
            if len(rest) > 0 and rest[0] == '"':
                end = rest.find('"', 1)
                if end > 1:
                    text_val = rest[1:end]
                    if text_val.strip():
                        text_nodes.append(text_val)

print(f'有文本的节点: {len(text_nodes)}')
for t in text_nodes[:15]:
    print(f'  "{t}"')
