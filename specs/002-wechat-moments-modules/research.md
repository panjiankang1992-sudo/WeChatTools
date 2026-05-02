# Research: 微信朋友圈模块化技术调研

**Feature**: 002-wechat-moments-modules
**Date**: 2026-05-02
**Status**: Complete

## 1. EasyOCR 页面状态检测

### Decision: 使用 EasyOCR 进行文字识别 + 关键词匹配判断页面状态

### Rationale

微信使用自定义渲染，控件树不可用。页面状态只能通过截图中的文字来识别。EasyOCR 是纯本地方案，不需要网络。

### Alternatives Considered

| 方案 | 优点 | 缺点 |
|------|------|------|
| Tesseract | 成熟稳定 | 中文识别率低 |
| 百度 OCR API | 识别率高 | 需要网络 |
| PaddleOCR | 中文支持好 | 体积大 |

### Implementation Pattern

```python
# 页面状态识别伪代码
def detect_page_state(screenshot_path):
    results = reader.readtext(screenshot_path)
    text_blocks = [r[1] for r in results]

    # 关键词匹配
    if any("发现" in t for t in text_blocks) and any("朋友圈" in t for t in text_blocks):
        return PageState.DISCOVER
    if any("微信" in t for t in text_blocks) and any("通讯录" in t for t in text_blocks):
        return PageState.MAIN_HOME
    # ...
```

### Performance Optimization

1. **缓存模型**：EasyOCR Reader 只初始化一次
2. **区域裁剪**：只识别屏幕的相关区域，而不是整屏
3. **置信度过滤**：低置信度结果不参与匹配

---

## 2. ADB 文件传输

### Decision: 使用 `adb pull` 和 `adb push` 进行文件传输

### Rationale

Android 开发绕不开 ADB，这是最直接的文件传输方式。

### Implementation Pattern

```python
import subprocess

def adb_pull(remote_path, local_path):
    """从手机拉取文件到本地"""
    result = subprocess.run(
        ['adb', 'pull', remote_path, local_path],
        capture_output=True, text=True
    )
    return result.returncode == 0

def adb_push(local_path, remote_path):
    """推送本地文件到手机"""
    result = subprocess.run(
        ['adb', 'push', local_path, remote_path],
        capture_output=True, text=True
    )
    return result.returncode == 0

def adb_shell_exists(path):
    """检查文件是否存在"""
    result = subprocess.run(
        ['adb', 'shell', 'test', '-e', path, '&&', 'echo', '1', '||', 'echo', '0'],
        capture_output=True, text=True
    )
    return '1' in result.stdout

def adb_mkdir(path):
    """创建目录"""
    subprocess.run(['adb', 'shell', 'mkdir', '-p', path])
```

### Large File Transfer

- 使用 `adb sync` 替代单文件 `adb pull` 会更快
- 大文件建议压缩后传输

---

## 3. 坐标导航模式

### Decision: 基于屏幕分辨率的比例坐标计算

### Rationale

不同设备屏幕分辨率不同，硬编码坐标不可移植。需要根据屏幕分辨率计算相对坐标。

### Implementation Pattern

```python
class CoordinateNavigator:
    def __init__(self, screen_width, screen_height):
        self.sw = screen_width
        self.sh = screen_height

    def tap(self, x_ratio, y_ratio):
        """点击相对坐标 (0-1)"""
        x = int(self.sw * x_ratio)
        y = int(self.sh * y_ratio)
        subprocess.run(['adb', 'shell', 'input', 'tap', str(x), str(y)])

    def swipe(self, x1_ratio, y1_ratio, x2_ratio, y2_ratio, duration_ms=300):
        """滑动"""
        x1, y1 = int(self.sw * x1_ratio), int(self.sh * y1_ratio)
        x2, y2 = int(self.sw * x2_ratio), int(self.sh * y2_ratio)
        subprocess.run([
            'adb', 'shell', 'input', 'swipe',
            str(x1), str(y1), str(x2), str(y2), str(duration_ms)
        ])

    def long_press(self, x_ratio, y_ratio, duration_ms=1000):
        """长按"""
        self.swipe(x_ratio, y_ratio, x_ratio, y_ratio, duration_ms)
```

### Known Coordinates (1440x3200)

| 元素 | 坐标 (x, y) | 相对比例 |
|------|-------------|----------|
| 底部导航"我" | (360, 3100) | (0.25, 0.97) |
| 朋友圈入口 | (720, 313) | (0.5, 0.1) |
| 发布按钮 | (1224, 384) | (0.85, 0.12) |
| 相机图标 | (1300, 200) | (0.9, 0.06) |

### Scroll Pattern

- 朋友圈列表上滑：`swipe(0.5, 0.8, 0.5, 0.3)` - 从下往上滑
- 列表高度约 4 个条目，先上滑加载更多

---

## 4. 多媒体文件管理策略

### Decision: 按任务ID建立文件夹，支持增量更新

### Rationale

避免重复下载，只下载本地不存在的文件。

### Implementation Pattern

```
DCIM/WeChatTask/
├── {task_id}/
│   ├── media_001.jpg
│   ├── media_002.jpg
│   └── metadata.json
└── {task_id2}/
    └── ...
```

### File Validation

```python
import os
import hashlib

def is_file_identical(local_path, remote_hash):
    """检查本地文件是否与远端一致"""
    if not os.path.exists(local_path):
        return False
    with open(local_path, 'rb') as f:
        local_hash = hashlib.md5(f.read()).hexdigest()
    return local_hash == remote_hash
```

---

## 5. 页面状态机

### Decision: 状态机模式管理页面导航

### Rationale

支持中断恢复：如果已经在目标页面，跳过前序步骤。

### State Diagram

```
微信主页
    │
    ▼
发现页 ──► 朋友圈页 ──► 相册选择页 ──► 媒体选择页 ──► 发布编辑页
    │                                       ▲
    ▼                                       │
我页面                                      │
    │                                       │
    ▼                                       │
相册页 ──► 我的朋友圈 ──► 详情页 ────────────┘
```

### Navigation with State Detection

```python
def ensure_page(target_state):
    """确保到达目标页面，不在则自动导航"""
    current = detect_page_state()
    if current == target_state:
        return True

    # 状态转换路径
    if target_state == PageState.MY_MOMENTS:
        if current == PageState.MAIN_HOME:
            goto_me()
        elif current == PageState.ME:
            goto_album()
        # ...
```

---

## 6. 关键技术决策汇总

| 决策项 | 选择 | 理由 |
|--------|------|------|
| OCR 引擎 | EasyOCR | 纯本地、中文支持好 |
| 文件传输 | ADB pull/push | Android 标准工具 |
| 导航方式 | 坐标点击 | 微信自定义渲染 |
| 状态检测 | OCR + 关键词匹配 | 唯一可行方案 |
| 多媒体存储 | DCIM/WeChatTask | 微信可访问的目录 |