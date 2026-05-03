"""
探索 uiautomator2 的无障碍能力

测试 dumpWindowHierarchy 在微信中受限时的替代方案
"""

import sys
sys.path.insert(0, 'src')

import uiautomator2 as u2
import json
import time

def test_device_info():
    """获取设备基本信息"""
    print("=== 设备信息 ===")
    device = u2.connect()
    info = device.info
    print(f"设备: {info.get('productName')}")
    print(f"屏幕: {info.get('displayWidth')}x{info.get('displayHeight')}")
    print(f"当前包名: {info.get('currentPackageName')}")
    return device

def test_dump_hierarchy():
    """测试 dumpWindowHierarchy"""
    print("\n=== 测试 dumpWindowHierarchy ===")
    device = u2.connect()

    # 尝试 dump
    try:
        content = device.dump_hierarchy()
        print(f"返回长度: {len(content)}")
        print(f"内容预览: {content[:500]}...")

        # 检查是否为空
        if '<hierarchy' in content and ('<node' in content or '/>' in content):
            print("✓ dump_hierarchy 返回了有效内容")
            return content
        else:
            print("✗ dump_hierarchy 返回了无效内容")
            return None
    except Exception as e:
        print(f"✗ dump_hierarchy 异常: {e}")
        return None

def test_jsonrpc_methods():
    """测试 jsonrpc 可用的方法"""
    print("\n=== 测试 jsonrpc 方法 ===")
    device = u2.connect()

    # 测试几个关键方法
    methods_to_test = [
        'dumpWindowHierarchy',
        'takeScreenshot',
        'deviceInfo',
        'getLastTraversedText',
        'getDeviceInfo',
    ]

    for method in methods_to_test:
        try:
            result = device.jsonrpc_call(method, timeout=5)
            print(f"✓ {method}: {str(result)[:100]}")
        except Exception as e:
            print(f"✗ {method}: {e}")

def test_alternative_dump():
    """测试替代的 dump 方法"""
    print("\n=== 测试替代 dump 方法 ===")
    device = u2.connect()

    # 尝试带参数的 dump
    try:
        # compressed=True 可能能绕过一些问题
        content = device.dump_hierarchy(compressed=True)
        print(f"compressed=True 返回长度: {len(content)}")
    except Exception as e:
        print(f"compressed=True 失败: {e}")

    try:
        # max_depth=1 只获取顶层
        content = device.dump_hierarchy(max_depth=1)
        print(f"max_depth=1 返回长度: {len(content)}")
    except Exception as e:
        print(f"max_depth=1 失败: {e}")

def test_focused_app():
    """获取当前焦点应用信息"""
    print("\n=== 焦点应用信息 ===")
    device = u2.connect()

    try:
        # 使用 selector 获取当前焦点
        info = device.info
        print(f"当前包名: {info.get('currentPackageName')}")
    except Exception as e:
        print(f"获取焦点应用失败: {e}")

def test_node_traversal():
    """测试直接遍历节点（如果有方法）"""
    print("\n=== 节点遍历测试 ===")
    device = u2.connect()

    # 检查是否有其他获取节点的方法
    try:
        # 尝试获取 UI 对象然后访问其属性
        # 这可能不工作，但值得一试
        xml = device.dump_hierarchy()
        if xml and '<node' in xml:
            print("✓ 可以获取 XML hierarchy")
            # 统计节点数量
            count = xml.count('<node ')
            print(f"  节点数量(约): {count}")
        else:
            print("✗ 无法获取有效 hierarchy")
    except Exception as e:
        print(f"节点遍历测试失败: {e}")

def main():
    print("开始探索 uiautomator2 的无障碍能力...")
    print("=" * 50)

    # 测试设备连接
    device = test_device_info()

    # 等待用户操作 - 让用户打开微信
    print("\n请打开微信朋友圈页面...")
    time.sleep(3)

    # 测试 dump hierarchy
    xml = test_dump_hierarchy()

    # 测试 jsonrpc 方法
    test_jsonrpc_methods()

    # 测试替代方法
    test_alternative_dump()

    # 节点遍历
    test_node_traversal()

    print("\n" + "=" * 50)
    print("探索完成")

    # 保存结果
    if xml:
        with open('debug_hierarchy.xml', 'w', encoding='utf-8') as f:
            f.write(xml)
        print("Hierarchy 已保存到 debug_hierarchy.xml")

if __name__ == '__main__':
    main()