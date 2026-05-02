import subprocess
import time
import os

# 使用adb screencap获取原始截图
print('使用screencap获取截图...')

# 先确保在桌面
subprocess.run(['adb', 'shell', 'input', 'keyevent', 'KEYCODE_HOME'], capture_output=True)
time.sleep(1)

# 启动微信
print('启动微信...')
subprocess.run(['adb', 'shell', 'am', 'start', '-W', '-n', 'com.tencent.mm/.ui.LauncherUI'], capture_output=True)
time.sleep(6)

# 使用screencap
result = subprocess.run(
    ['adb', 'shell', 'screencap', '-p', '/sdcard/screen.png'],
    capture_output=True
)
print('screencap返回:', result.returncode)

# 拉取截图
subprocess.run(['adb', 'pull', '/sdcard/screen.png', 'D:/MyCode/WeChatTools/adb_screen.png'], capture_output=True)
print('截图已保存')

# 检查文件大小
if os.path.exists('D:/MyCode/WeChatTools/adb_screen.png'):
    size = os.path.getsize('D:/MyCode/WeChatTools/adb_screen.png')
    print(f'文件大小: {size} bytes')

# 同时获取UI dump
result = subprocess.run(
    ['adb', 'shell', 'uiautomator', 'dump'],
    capture_output=True
)
print('uiautomator dump返回:', result.returncode)

# 查看dump文件
result2 = subprocess.run(
    ['adb', 'shell', 'cat', '/sdcard/window_dump.xml'],
    capture_output=True
)
print(f'dump内容长度: {len(result2.stdout)}')
print('前500字符:', result2.stdout[:500].decode('utf-8', errors='replace'))
