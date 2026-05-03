import sys, os
sys.path.insert(0, 'src')
import uiautomator2 as u2
from services.ocr import ocr_image
import tempfile

device = u2.connect()
temp_path = os.path.join(tempfile.gettempdir(), 'debug_ocr.png')
device.screenshot(temp_path)

results = ocr_image(temp_path)
print(f'识别到 {len(results)} 个元素:')
for r in results:
    print(f'  [{r.confidence:.2f}] "{r.text}" @ ({r.center_x}, {r.center_y})')

# 测试关键字
print('\n关键字匹配:')
keywords = ['微信', '通讯录', '发现', '我', '朋友圈', '相机', '从相册', '发表', '发布', '确定']
for kw in keywords:
    for r in results:
        if kw in r.text:
            print(f'  找到 {kw}: {r.text}')
            break
    else:
        print(f'  未找到 {kw}')