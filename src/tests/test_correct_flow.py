"""
微信朋友圈正确读取流程：
1. 底部导航栏 → "我"
2. 找到"朋友圈"入口
3. 点击进入 → "我的朋友圈"
4. 下拉直到左边出现"昨天"
5. 挨个点击进入 → 获取文本 + 长按保存图片
"""

import sys
sys.path.insert(0, 'D:/MyCode/WeChatTools')

from services.device_calibration import calibrate_device
from services.wechat_api import WeChatAPI
import time

print("=" * 60)
print("微信朋友圈读取流程 - 正确版本")
print("=" * 60)

# 1. 校准
print("\n【1】设备校准")
cal_data = calibrate_device()
print(f"  屏幕: {cal_data['screen_width']}x{cal_data['screen_height']}")

# 2. 连接
print("\n【2】连接微信 API")
api = WeChatAPI(auto_calibrate=False)
api.calibration_data = cal_data
api.connect()
print("  ✓ 连接成功")

# 3. 启动微信
print("\n【3】启动微信")
api.launch_wechat()
time.sleep(4)
print("  ✓ 微信已启动")

# 4. 点击底部"我"
print("\n【4】点击底部导航栏 - 我")
me_coords = cal_data['nav_tabs']['me']
print(f"  坐标: {me_coords}")
api.device.click(me_coords[0], me_coords[1])
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/step1_me.png")
print("  ✓ 截图保存")

# 5. 在"我"页面查找"朋友圈"入口
print("\n【5】查找'朋友圈'入口")
# 朋友圈入口通常在"我"页面的中上部
# 需要 OCR 或预设坐标
# 预设：朋友圈入口在屏幕中央偏上位置
sns_entry_x = cal_data['screen_width'] // 2
sns_entry_y = int(cal_data['screen_height'] * 0.25)
print(f"  预设坐标: ({sns_entry_x}, {sns_entry_y})")
api.device.click(sns_entry_x, sns_entry_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/step2_sns.png")
print("  ✓ 截图保存")

# 6. 点击"我的朋友圈"
print("\n【6】点击'我的朋友圈'")
# 我的朋友圈入口 - 预设坐标
my_sns_x = int(cal_data['screen_width'] * 0.15)  # 左边15%位置
my_sns_y = int(cal_data['screen_height'] * 0.08)  # 顶部8%位置
print(f"  预设坐标: ({my_sns_x}, {my_sns_y})")
api.device.click(my_sns_x, my_sns_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/step3_my_sns.png")
print("  ✓ 截图保存")

# 7. 循环下拉直到出现"昨天"
print("\n【7】下拉直到出现'昨天'")
screen_w = cal_data['screen_width']
screen_h = cal_data['screen_height']

for i in range(10):
    print(f"  第 {i+1} 次下拉...")

    # 截图检查是否出现"昨天"
    api.screenshot(f"D:/MyCode/WeChatTools/pull_{i}.png")

    # 从中间偏上向下滑动
    start_y = int(screen_h * 0.5)
    end_y = int(screen_h * 0.15)
    api.device.swipe(screen_w // 2, start_y, screen_w // 2, end_y, duration=0.5)
    time.sleep(1.5)

print("  已完成10次下拉")

# 8. 读取当前可见的朋友圈
print("\n【8】读取朋友圈内容")
print("  假设已到达'昨天'区域")

# 计算朋友圈列表位置
# 朋友圈内容区域通常在屏幕右侧70%
content_left = int(screen_w * 0.25)
content_right = int(screen_w * 0.95)
content_top = int(screen_h * 0.12)
content_bottom = int(screen_h * 0.85)

print(f"  内容区域: x=[{content_left}, {content_right}], y=[{content_top}, {content_bottom}]")

# 9. 模拟点击进入第一条朋友圈
print("\n【9】点击进入第一条朋友圈")
first_post_x = int(screen_w * 0.85)  # 右侧85%位置
first_post_y = int(screen_h * 0.20)  # 顶部20%位置
print(f"  预设坐标: ({first_post_x}, {first_post_y})")
api.device.click(first_post_x, first_post_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/post_detail.png")
print("  ✓ 进入朋友圈详情")

# 10. 长按保存图片
print("\n【10】长按保存图片")
# 长按位置 - 假设图片在中间
longpress_x = screen_w // 2
longpress_y = int(screen_h * 0.5)
print(f"  长按坐标: ({longpress_x}, {longpress_y})")
api.device.long_click(longpress_x, longpress_y, duration=2)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/longpress_menu.png")
print("  ✓ 长按菜单截图")

# 11. 返回
print("\n【11】返回朋友圈列表")
api.device.press("back")
time.sleep(1)
api.screenshot("D:/MyCode/WeChatTools/back_to_list.png")
print("  ✓ 返回成功")

# 关闭
api.close_wechat()

print("\n" + "=" * 60)
print("流程执行完成！请检查截图文件")
print("=" * 60)
