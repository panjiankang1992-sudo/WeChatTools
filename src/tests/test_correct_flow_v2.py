"""
微信朋友圈正确读取流程 v2：
1. 底部导航栏 → "我"
2. 点击"朋友圈"入口
3. 找"我的朋友圈"选项
4. 下拉到"昨天"
5. 点击进入具体内容获取富文本
6. 长按保存图片
"""

import sys
sys.path.insert(0, 'D:/MyCode/WeChatTools')

from services.device_calibration import calibrate_device
from services.wechat_api import WeChatAPI
import time

print("=" * 60)
print("微信朋友圈读取流程 v2")
print("=" * 60)

# 校准
cal_data = calibrate_device()
print(f"屏幕: {cal_data['screen_width']}x{cal_data['screen_height']}")

# 连接
api = WeChatAPI(auto_calibrate=False)
api.calibration_data = cal_data
api.connect()

# 启动微信
api.launch_wechat()
time.sleep(4)

# 1. 点击"我"
print("\n【1】点击底部'我'")
me_coords = cal_data['nav_tabs']['me']
api.device.click(me_coords[0], me_coords[1])
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_step1_me.png")

# 2. 在"我"页面点击"朋友圈"
print("\n【2】点击'朋友圈'入口")
# 从step1截图看，"朋友圈"在屏幕中央偏左位置
# 粗略估计: x=500, y=1500
sns_entry_x = 500
sns_entry_y = 1500
api.device.click(sns_entry_x, sns_entry_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_step2_sns_list.png")

# 3. 此时应该出现朋友圈列表
print("\n【3】等待加载朋友圈列表...")
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_step3_sns_feed.png")

# 4. 下拉刷新
print("\n【4】下拉刷新...")
screen_w = cal_data['screen_width']
screen_h = cal_data['screen_height']

# 从顶部向下拉刷新
api.device.swipe(screen_w // 2, int(screen_h * 0.1), screen_w // 2, int(screen_h * 0.4), duration=0.5)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_step4_refresh.png")

# 5. 开始下拉查找"昨天"
print("\n【5】下拉查找'昨天'...")
found_yesterday = False

for i in range(15):
    api.screenshot(f"D:/MyCode/WeChatTools/v2_pull_{i}.png")

    # 检查是否出现"昨天"标签
    # 从之前截图看，"昨天"在左侧，约 x=70-150, y=300-400

    # 模拟下拉动作：从中间向下
    start_y = int(screen_h * 0.6)
    end_y = int(screen_h * 0.2)
    api.device.swipe(screen_w // 2, start_y, screen_w // 2, end_y, duration=0.8)
    time.sleep(1.5)

    print(f"  第 {i+1} 次下拉")

print("\n【6】查找完成后，读取当前页面的内容")

# 6. 读取当前可见的朋友圈
# 朋友圈内容通常在右侧 70%
# 时间标签在左侧 15%

print("\n读取朋友圈列表...")
api.screenshot("D:/MyCode/WeChatTools/v2_current_feed.png")

# 7. 点击第一条朋友圈进入详情
print("\n【7】点击第一条朋友圈进入详情")
# 从截图看，第一条朋友圈应该在 y=400-800 区域
first_post_x = int(screen_w * 0.85)  # 右侧
first_post_y = int(screen_h * 0.15)   # 顶部区域

api.device.click(first_post_x, first_post_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_post_detail.png")

# 8. 在详情页，长按保存图片
print("\n【8】长按图片保存")
# 图片通常在屏幕中央
img_x = screen_w // 2
img_y = int(screen_h * 0.5)

api.device.long_click(img_x, img_y, duration=2)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v2_longpress.png")

# 9. 返回
print("\n【9】返回")
api.device.press("back")
time.sleep(1)
api.device.press("back")
time.sleep(1)
api.screenshot("D:/MyCode/WeChatTools/v2_back.png")

api.close_wechat()

print("\n" + "=" * 60)
print("流程完成，请检查截图")
print("=" * 60)
