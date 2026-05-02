import uiautomator2 as u2
import time
import re

d = u2.connect()

print('=== 测试: 启动微信不按键 ===')

# 强制停止微信
d.app_stop('com.tencent.mm')
time.sleep(1)

# 启动微信
print('启动微信...')
d.app_start('com.tencent.mm', wait=True, stop=True)

# 分阶段等待并检查
for i in range(1, 11):
    time.sleep(1)
    print(f'  {i}秒...')

    # 检查当前activity
    if i % 3 == 0:
        curr = d.app_current()
        print(f'    当前activity: {curr.get("activity", "unknown")}')

        # 获取UI
        xml = d.dump_hierarchy()

        # 提取有意义文本
        texts = re.findall(r'text="([^"]+)"', xml)
        texts = [t.strip() for t in texts if t.strip() and len(t) > 1]

        # 检查是否有微信相关文本
        wx_texts = [t for t in texts if any(kw in t for kw in ['微信', '发现', '通讯录', '朋友圈', '我', '聊天'])]
        if wx_texts:
            print(f'    发现微信相关: {wx_texts[:5]}')

# 最终截图
print('\n最终截图...')
d.screenshot('D:/MyCode/WeChatTools/final_screen.png')

# 最终UI
xml = d.dump_hierarchy()
texts = re.findall(r'text="([^"]+)"', xml)
texts = [t.strip() for t in texts if t.strip() and len(t) > 1]

print(f'\n所有文本 ({len(texts)}个):')
for t in texts[:30]:
    print(f'  "{t}"')

# 检查是否在微信主界面
curr = d.app_current()
print(f'\n当前activity: {curr}')

# 尝试点击发现
if '发现' in texts:
    print('\n找到发现按钮!')
else:
    print('\n未找到发现按钮')
    # 显示更多文本
    if len(texts) > 30:
        print(f'更多文本 ({len(texts)-30}个):')
        for t in texts[30:50]:
            print(f'  "{t}"')
