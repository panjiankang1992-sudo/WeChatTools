"""
微信朋友圈自动化 - 生产方案测试
使用预设坐标 + 轻量级图像验证
"""
import uiautomator2 as u2
import time
import cv2
import numpy as np

# 连接设备
d = u2.connect()
print(f"设备: {d.info['productName']}")
print(f"屏幕: {d.info['displayWidth']}x{d.info['displayHeight']}")

# 预设的固定坐标（基于1440x3200屏幕）
# 这些坐标需要根据实际设备校准
SCREEN_W = d.info['displayWidth']   # 1440
SCREEN_H = d.info['displayHeight']  # 3200

# 底部导航栏坐标（微信4个tab）
TAB_WEIXIN = (180, 3100)      # 微信
TAB_CONTACTS = (450, 3100)    # 通讯录
TAB_DISCOVER = (990, 3100)     # 发现 (实际计算: 1440 * 2.75/4 = 990)
TAB_ME = (1260, 3100)         # 我

# 朋友圈相关坐标
SNS_ENTRY = (720, 315)        # 发现页面中的朋友圈入口
SNS_REFRESH = (720, 200)       # 朋友圈下拉刷新起点
SNS_FIRST_POST_Y = 800         # 第一条朋友圈的Y坐标范围

def navigate_to_moments():
    """导航到朋友圈"""
    print("\n=== 导航到朋友圈 ===")

    # 确保在桌面
    d.press('home')
    time.sleep(1)

    # 启动微信
    print("1. 启动微信...")
    d.app_start('com.tencent.mm', wait=True, stop=True)
    time.sleep(4)

    # 点击发现
    print("2. 点击发现...")
    d.click(*TAB_DISCOVER)
    time.sleep(2)

    # 点击朋友圈
    print("3. 点击朋友圈...")
    d.click(*SNS_ENTRY)
    time.sleep(3)

    # 验证是否在朋友圈
    curr = d.app_current()
    if 'sns' in curr.get('activity', ''):
        print("✓ 成功进入朋友圈!")
        return True
    else:
        print(f"当前activity: {curr.get('activity')}")
        return False

def scroll_moments():
    """滑动朋友圈"""
    print("\n=== 滑动朋友圈 ===")

    # 从中间偏上位置向下滑动
    start_y = int(SCREEN_H * 0.4)
    end_y = int(SCREEN_H * 0.8)

    print(f"从 ({SCREEN_W//2}, {start_y}) 滑动到 ({SCREEN_W//2}, {end_y})")
    d.swipe(SCREEN_W // 2, start_y, SCREEN_W // 2, end_y, duration=0.5)
    time.sleep(2)
    print("✓ 滑动完成")

def take_screenshot():
    """截图"""
    path = 'D:/MyCode/WeChatTools/production_test.png'
    d.screenshot(path)
    return path

def verify_image_simple(template_path, threshold=0.8):
    """
    简单的图像验证 - 使用模板匹配
    返回是否找到以及位置
    """
    # 读取截图
    screenshot = cv2.imread('D:/MyCode/WeChatTools/production_test.png')
    template = cv2.imread(template_path)

    if template is None:
        return False, None

    # 模板匹配
    result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

    if max_val >= threshold:
        h, w = template.shape[:2]
        center = (max_loc[0] + w//2, max_loc[1] + h//2)
        return True, center
    return False, None

# 执行测试
print("=" * 50)
print("微信朋友圈自动化测试")
print("=" * 50)

success = navigate_to_moments()

if success:
    print("\n截图...")
    take_screenshot()

    print("\n滑动测试...")
    scroll_moments()

    print("\n当前 activity:")
    curr = d.app_current()
    print(f"  {curr}")

print("\n=== 测试完成 ===")
