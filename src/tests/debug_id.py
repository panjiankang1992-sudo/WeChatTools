import uiautomator2 as u2
import time
import re

d = u2.connect()

# 在朋友圈页面尝试获取所有有resource-id的元素
print('在朋友圈页面获取UI...')
time.sleep(2)

# 使用 xpath 查找所有有ID的元素
print('\n=== XPath 查找有resource-id的元素 ===')
xml = d.dump_hierarchy()
print(f'XML长度: {len(xml)}')

# 查找所有带resource-id的节点
id_pattern = re.compile(r'resource-id="([^"]+)"')
ids = set(id_pattern.findall(xml))
print(f'找到 {len(ids)} 个不同的resource-id:')
for rid in sorted(ids)[:30]:
    print(f'  {rid}')

# 尝试用selector查找
print('\n=== 尝试用selector查找 ===')

# 尝试一些可能的ID
test_ids = [
    'com.tencent.mm:id/b4k',
    'com.tencent.mm:id/d2v',
    'com.tencent.mm:id/cnx',
    'com.tencent.mm:id/a4h',  # 朋友圈按钮
]

for tid in test_ids:
    try:
        if d(resourceId=tid).exists(timeout=1):
            print(f'  找到: {tid}')
        else:
            print(f'  未找到: {tid}')
    except Exception as e:
        print(f'  错误 {tid}: {e}')

# 查看UI结构
print('\n=== 查看UI层级 ===')
xml2 = d.dump_hierarchy(compressed=False, pretty=True)
print(f'XML长度: {len(xml2)}')

# 保存完整XML
with open('D:/MyCode/WeChatTools/sns_ui.xml', 'w', encoding='utf-8') as f:
    f.write(xml2)
print('已保存到 sns_ui.xml')

# 查找text="朋友圈"的元素
if '朋友圈' in xml:
    print('\n找到包含"朋友圈"的节点')
else:
    print('\nXML中未找到"朋友圈"文本')

# 查找有content-desc的节点
cd_pattern = re.compile(r'content-desc="([^"]+)"')
cds = set(cd_pattern.findall(xml))
print(f'\n找到 {len(cds)} 个content-desc:')
for cd in sorted(cds)[:20]:
    if cd.strip():
        print(f'  "{cd}"')
