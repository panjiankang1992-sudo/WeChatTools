import subprocess
import time
import os

print('=== 尝试 ADB 原生 uiautomator dump ===')

# 使用 ADB shell uiautomator dump
print('\n1. 使用 uiautomator dump...')
result = subprocess.run(
    ['adb', 'shell', 'uiautomator', 'dump', '/sdcard/dump.xml'],
    capture_output=True
)
print(f'   返回: {result.returncode}')
print(f'   stderr: {result.stderr.decode()}')

# 拉取dump文件
print('\n2. 拉取dump文件...')
if os.path.exists('D:/MyCode/WeChatTools/adb_dump.xml'):
    os.remove('D:/MyCode/WeChatTools/adb_dump.xml')

result2 = subprocess.run(
    ['adb', 'pull', '/sdcard/dump.xml', 'D:/MyCode/WeChatTools/adb_dump.xml'],
    capture_output=True
)
print(f'   返回: {result2.returncode}')

# 读取并分析
if os.path.exists('D:/MyCode/WeChatTools/adb_dump.xml'):
    with open('D:/MyCode/WeChatTools/adb_dump.xml', 'r', encoding='utf-8') as f:
        content = f.read()
    print(f'\n3. dump内容长度: {len(content)}')

    # 查找微信相关
    import re
    ids = re.findall(r'resource-id="([^"]+)"', content)
    ids = [i for i in ids if 'tencent' in i.lower()]
    print(f'   微信IDs: {ids[:20]}')

    texts = re.findall(r'text="([^"]+)"', content)
    texts = [t for t in texts if t.strip() and len(t) > 1]
    print(f'\n   文本: {texts[:20]}')
else:
    print('   dump文件不存在')

# 尝试使用Accessibility服务
print('\n4. 尝试通过 Accessibility 获取...')
result3 = subprocess.run(
    ['adb', 'shell', 'dumpsys', 'accessibility'],
    capture_output=True
)
# 查找是否有WeChat相关
if b'com.tencent.mm' in result3.stdout:
    print('   WeChat在Accessibility服务中')
else:
    print('   WeChat未在Accessibility服务中')
