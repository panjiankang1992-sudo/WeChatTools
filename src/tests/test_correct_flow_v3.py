"""
微信朋友圈正确读取流程 v3：
1. 底部导航栏 → "我"
2. 点击"朋友圈"入口
3. 点击头像进入"我的朋友圈"
4. 下拉到"昨天"
5. 读取自己发布的朋友圈内容
"""

import sys
sys.path.insert(0, 'D:/MyCode/WeChatTools')

from services.device_calibration import calibrate_device
from services.wechat_api import WeChatAPI
import time

print("=" * 60)
print("微信朋友圈读取流程 v3 - 我的朋友圈")
print("=" * 60)

cal_data = calibrate_device()
screen_w = cal_data['screen_width']
screen_h = cal_data['screen_height']
print(f"屏幕: {screen_w}x{screen_h}")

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
api.screenshot("D:/MyCode/WeChatTools/v3_step1.png")

# 2. 点击"朋友圈"
print("\n【2】点击'朋友圈'入口")
# 朋友圈入口在"我"页面中央偏左
sns_x = 500
sns_y = 1500
api.device.click(sns_x, sns_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v3_step2.png")

# 3. 此时在朋友圈页面，点击右上角头像进入"我的朋友圈"
print("\n【3】点击右上角头像进入'我的朋友圈'")
# 头像在右上角
avatar_x = int(screen_w * 0.88)  # 右侧88%
avatar_y = int(screen_h * 0.08)   # 顶部8%
api.device.click(avatar_x, avatar_y)
time.sleep(3)
api.screenshot("D:/MyCode/WeChatTools/v3_step3_my_sns.png")

# 4. 现在应该在"我的朋友圈"页面
# 检查是否进入正确页面
print("\n【4】检查当前页面状态")
api.screenshot("D:/MyCode/WeChatTools/v3_step4.png")

# 5. 下拉到"昨天"
print("\n【5】下拉找到'昨天'")
for i in range(10):
    api.screenshot(f"D:/MyCode/WeChatTools/v3_pull_{i}.png")

    # 从中间向下拉
    start_y = int(screen_h * 0.6)
    end_y = int(screen_h * 0.2)
    api.device.swipe(screen_w // 2, start_y, screen_w // 2, end_y, duration=0.8)
    time.sleep(1.5)

    print(f"  第 {i+1} 次下拉")

# 6. 读取当前页面内容
print("\n【6】读取当前页面")
api.screenshot("D:/MyCode/WeChatTools/v3_current.png")

# 7. 点击第一条朋友圈
print("\n【7】点击第一条朋友圈")
# 朋友圈内容在右侧，y约15%-80%
first_x = int(screen_w * 0.85)
first_y = int(screen_h * 0.18)
api.device.click(first_x, first_y)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v3_detail.png")

# 8. 获取内容
print("\n【8】查看详情")
time.sleep(2)

# 9. 长按保存图片（如果有）
print("\n【9】长按图片保存")
# 图片通常在中央
img_x = screen_w // 2
img_y = int(screen_h * 0.5)
api.device.long_click(img_x, img_y, duration=2)
time.sleep(2)
api.screenshot("D:/MyCode/WeChatTools/v3_longpress.png")

# 10. 返回
print("\n【10】返回")
api.device.press("back")
time.sleep(1)
api.screenshot("D:/MyCode/WeChatTools/v3_back.png")

api.close_wechat()

print("\n" + "=" * 60)
print("v3 流程完成，请检查截图确认是否在'我的朋友圈'")
print("=" * 60)
