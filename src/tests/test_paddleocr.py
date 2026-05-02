"""
PaddleOCR 微信朋友圈文字识别测试
纯本地 OCR 方案，不依赖外部 API
"""
from paddleocr import PaddleOCR
import time
import uiautomator2 as u2

# 初始化 PaddleOCR - 使用中文模型
print("初始化 PaddleOCR...")
ocr = PaddleOCR(
    lang="ch",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False
)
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
d.screenshot('D:/MyCode/WeChatTools/ocr_test.png')

# OCR 识别
print("\n执行 OCR 识别...")
img_path = 'D:/MyCode/WeChatTools/ocr_test.png'
result = ocr.predict(input=img_path)

# 解析结果
print("\n=== OCR 识别结果 ===")
all_text = []
for res in result:
    res_json = res.json()
    if 'dt_polys' in res_json.get('res', {}):
        # 新版本格式
        dt_polys = res_json['res']['dt_polys']
        dt_scores = res_json['res'].get('dt_scores', [])
        for i, poly in enumerate(dt_polys):
            score = dt_scores[i] if i < len(dt_scores) else 0
            print(f"  文字区域 {i}: 坐标={poly}, 置信度={score:.2f}")
    elif 'rec_result' in str(res_json):
        # 另一种格式
        print(res_json)

print("\n=== 完整 JSON ===")
for res in result:
    res.print()

print("\n完成!")
