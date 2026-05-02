"""
EasyOCR 微信朋友圈文字识别测试
纯本地 OCR 方案，不依赖外部 API
"""
import easyocr
import uiautomator2 as u2
import time

# 初始化 EasyOCR - 支持中文和英文
print("初始化 EasyOCR...")
reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=True)
print("初始化完成")

# 连接设备
d = u2.connect()
print(f"设备: {d.info['productName']}")

# 确保在朋友圈页面
print("\n确保在朋友圈页面...")
d.app_start('com.tencent.mm', wait=True, stop=True)
time.sleep(5)

# 点击发现
print("点击发现...")
d.click(900, 3080)
time.sleep(2)

# 点击朋友圈
print("点击朋友圈...")
d.click(720, 315)
time.sleep(3)

# 截图
print("截图...")
img_path = 'D:/MyCode/WeChatTools/easyocr_test.png'
d.screenshot(img_path)

# OCR 识别
print("\n执行 OCR 识别...")
results = reader.readtext(img_path)

# 解析结果
print("\n=== OCR 识别结果 ===")
found_items = []
for (bbox, text, confidence) in results:
    if confidence > 0.3 and text.strip():
        # 计算中心坐标
        x_coords = [point[0] for point in bbox]
        y_coords = [point[1] for point in bbox]
        center_x = int(sum(x_coords) / 4)
        center_y = int(sum(y_coords) / 4)
        print(f"  文字: '{text}' | 坐标: ({center_x}, {center_y}) | 置信度: {confidence:.2f}")
        found_items.append({
            'text': text,
            'x': center_x,
            'y': center_y,
            'confidence': confidence
        })

# 查找特定按钮
print("\n=== 查找特定按钮 ===")
target_texts = ['朋友圈', '发现', '微信', '通讯录', '我']
for target in target_texts:
    for item in found_items:
        if target in item['text']:
            print(f"  找到 '{target}' at ({item['x']}, {item['y']})")

print("\n完成!")
