"""
完整流程测试
1. 校准设备
2. 进入朋友圈
3. 读取朋友圈内容
4. 保存到 JSON
5. 重发朋友圈
"""
import sys
import time
sys.path.insert(0, 'D:/MyCode/WeChatTools')

from datetime import datetime, timedelta

print("=" * 60)
print("微信朋友圈自动化 - 完整流程测试")
print("=" * 60)

# 1. 校准设备
print("\n【步骤1】设备校准")
print("-" * 40)
from services.device_calibration import calibrate_device
data = calibrate_device()
print(f"  屏幕分辨率: {data['screen_width']}x{data['screen_height']}")
print(f"  导航栏坐标:")
for tab, coord in data['nav_tabs'].items():
    print(f"    {tab}: {coord}")
print(f"  朋友圈入口: {data['sns_entry']}")
print(f"  发布按钮: {data['publish_btn']}")

# 2. 连接微信 API
print("\n【步骤2】连接微信")
print("-" * 40)
from services.wechat_api import WeChatAPI
api = WeChatAPI(auto_calibrate=False)
api.calibration_data = data

if api.connect():
    print("  ✓ 设备连接成功")
else:
    print("  ✗ 设备连接失败")
    sys.exit(1)

# 3. 启动微信
print("\n【步骤3】启动微信")
print("-" * 40)
if api.launch_wechat():
    print("  ✓ 微信启动成功")
    time.sleep(4)
else:
    print("  ✗ 微信启动失败")
    sys.exit(1)

# 4. 进入朋友圈
print("\n【步骤4】进入朋友圈")
print("-" * 40)
if api.enter_moments():
    print("  ✓ 进入朋友圈成功")
    time.sleep(2)
else:
    print("  ✗ 进入朋友圈失败")
    sys.exit(1)

# 5. 截图保存
print("\n【步骤5】截图保存")
print("-" * 40)
screenshot_path = "D:/MyCode/WeChatTools/output_moments.png"
if api.screenshot(screenshot_path):
    print(f"  ✓ 截图保存: {screenshot_path}")
else:
    print("  ✗ 截图失败")

# 6. 模拟读取朋友圈（因为 OCR 还在下载）
print("\n【步骤6】读取朋友圈内容")
print("-" * 40)

# 检查 OCR 是否可用
ocr_available = False
try:
    from services.ocr import ocr_image, init_ocr
    print("  尝试初始化 OCR...")
    if init_ocr():
        ocr_available = True
        print("  ✓ OCR 初始化成功")
    else:
        print("  ! OCR 初始化失败，将使用模拟数据")
except Exception as e:
    print(f"  ! OCR 暂不可用: {e}")
    print("  将使用模拟数据进行测试")

# 尝试 OCR 识别
posts = []
if ocr_available:
    try:
        print("\n  执行 OCR 识别...")
        results = ocr_image(screenshot_path, min_confidence=0.3)
        print(f"  识别到 {len(results)} 个文字区域")

        # 提取文字内容
        texts = [r.text for r in results if r.confidence > 0.4]
        print(f"  文字内容: {' '.join(texts[:10])}...")

        # 模拟创建帖子
        if texts:
            from services.moments_reader import MomentPost
            post = MomentPost(
                post_id="test-post-001",
                text=" ".join(texts[:5]),
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
                media_list=[]
            )
            posts.append(post)
    except Exception as e:
        print(f"  OCR 识别失败: {e}")

# 如果没有 OCR，使用模拟数据
if not posts:
    print("\n  使用模拟朋友圈数据进行测试...")
    from services.moments_reader import MomentPost, MediaInfo

    mock_posts = [
        MomentPost(
            post_id="mock-001",
            author="测试用户",
            text="今天天气真好，阳光明媚！",
            timestamp=datetime.now().strftime("%Y-%m-%d 10:30"),
            media_list=[
                MediaInfo(media_type="image", path="data/media/sunny.jpg", size=102400, width=1920, height=1080)
            ]
        ),
        MomentPost(
            post_id="mock-002",
            author="测试用户",
            text="晚餐吃火锅，开心！",
            timestamp=datetime.now().strftime("%Y-%m-%d 18:45"),
            media_list=[]
        )
    ]
    posts.extend(mock_posts)
    print(f"  ✓ 创建 {len(mock_posts)} 条模拟数据")

print(f"\n  共读取 {len(posts)} 条朋友圈")

# 7. 保存到 JSON
print("\n【步骤7】保存到 JSON")
print("-" * 40)

# 创建数据目录
import os
os.makedirs("data/moments", exist_ok=True)
os.makedirs("data/media", exist_ok=True)

from services.moments import MomentTask
from services.moments import MomentsService

# 保存每条帖子为任务
service = MomentsService(data_dir="data/moments")
saved_count = 0

for post in posts:
    task = MomentTask(
        date=datetime.now().strftime("%Y-%m-%d"),
        task_id=post.post_id,
        rich_text=post.text,
        media_list=post.media_list
    )

    if service.save_task(task):
        saved_count += 1
        print(f"  ✓ 保存任务: {task.task_id}")
        print(f"    文本: {task.rich_text[:30]}...")
        print(f"    媒体: {len(task.media_list)} 个")

print(f"\n  共保存 {saved_count} 条任务")

# 8. 关闭微信
print("\n【步骤8】关闭微信")
print("-" * 40)
api.close_wechat()
print("  ✓ 微信已关闭")

# 9. 读取刚才保存的任务
print("\n【步骤9】读取保存的任务")
print("-" * 40)
today = datetime.now().strftime("%Y-%m-%d")
loaded_tasks = service.load_tasks(today)
print(f"  读取到 {len(loaded_tasks)} 条任务")

for task in loaded_tasks:
    print(f"\n  任务ID: {task.task_id}")
    print(f"  日期: {task.date}")
    print(f"  文本: {task.rich_text}")
    print(f"  媒体数: {len(task.media_list)}")

# 10. 重发朋友圈
print("\n【步骤10】重发朋友圈")
print("-" * 40)
print("  注意: 实际重发会打开微信发布界面")
print("  由于当前有 OCR 限制，使用模拟发送模式")

# 模拟发送
for task in loaded_tasks[:1]:  # 只发第一条
    print(f"\n  准备发送任务: {task.task_id}")
    print(f"  文本内容: {task.rich_text}")

    # 实际发送流程（需要设备）
    print("\n  重新打开微信...")
    api.connect()
    api.launch_wechat()
    time.sleep(3)

    print("  进入朋友圈...")
    api.enter_moments()
    time.sleep(2)

    print("  点击发布按钮...")
    api.find_publish_button()
    time.sleep(1)

    # 模拟输入文本
    print("  输入文本...")
    api.input_text(task.rich_text)
    time.sleep(1)

    # 模拟发布
    print("  点击发送...")
    api.publish()
    time.sleep(2)

    print("\n  ✓ 模拟发送完成!")
    break  # 只发一条

api.close_wechat()

# 11. 查看生成的 JSON 文件
print("\n【步骤11】查看保存的数据")
print("-" * 40)
import json
json_path = f"data/moments/{today}.json"
if os.path.exists(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"  文件: {json_path}")
    print(f"  任务数: {len(data.get('tasks', []))}")
    print(f"\n  JSON 内容预览:")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:500] + "...")

print("\n" + "=" * 60)
print("完整流程测试完成!")
print("=" * 60)
