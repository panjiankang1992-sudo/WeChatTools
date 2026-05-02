"""
Airtest 微信朋友圈自动化测试
基于图像识别的本地方案
"""
from airtest.core.api import *
from airtest.core.settings import Settings as ST
import time

# 设置更高的识别阈值
ST.THRESHOLD = 0.75

# 连接设备
print("连接设备...")
try:
    connect_device("Android:///d92935f8")
    dev = device()
    print(f"设备: {dev}")

    # 截图保存
    snapshot("D:/MyCode/WeChatTools/airtest_screen.png")
    print("截图已保存")

except Exception as e:
    print(f"连接失败: {e}")
    print("\n尝试备用方式...")

    # 备用方式：直接使用 Android 类
    from airtest.core.android.android import Android
    dev = Android("d92935f8")
    print(f"备用设备: {dev}")

print("\n测试完成")
