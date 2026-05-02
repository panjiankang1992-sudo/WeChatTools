# Quickstart: 微信朋友圈模块化

**Feature**: 002-wechat-moments-modules
**Date**: 2026-05-02

## 环境要求

- Python 3.11+
- Android 设备（开启 USB 调试）
- ADB 已安装并配置

## 安装步骤

### 1. 安装依赖

```bash
pip install uiautomator2 easyocr opencv-python
```

### 2. 安装 EasyOCR 模型

模型文件已保存在 `src/models/easyocr/`，无需额外下载。

### 3. 连接设备

```bash
adb devices
```

确保设备已连接并授权 USB 调试。

### 4. 校准设备

```bash
python src/main.py calibrate
```

校准数据会保存到 `data/calibration.json`。

## 使用示例

### 校准设备

```bash
# 首次校准
python src/main.py calibrate

# 强制重新校准
python src/main.py calibrate --force
```

### 读取朋友圈

```bash
# 读取昨天朋友圈
python src/main.py read

# 读取指定日期朋友圈
python src/main.py read --date 2026-05-01

# 重发指定日期的朋友圈
python src/main.py send --date 2026-05-01

# 列出可用日期
python src/main.py list
```

### 发布朋友圈

```bash
# 发布指定任务
python src/main.py publish --task-id 2026-05-01-001

# 清理无效文件
python src/main.py clean
```

### 配置文件

设备校准数据保存在 `data/calibration.json`。

任务数据保存在 `data/moments/{date}.json`。

## 故障排查

### 微信未安装

```
错误: E01 - 微信未安装
解决: 确保微信包名为 com.tencent.mm 或 com.tencent.mm:toolsmp
```

### 校准数据缺失

```
错误: E02 - 校准数据缺失
解决: 运行 python main.py calibrate --force
```

### OCR 识别失败

```
错误: E04 - OCR 识别失败
解决: 检查屏幕是否清晰，确保光线充足
```

## 目录结构

```
WeChatTools/
├── src/
│   ├── main.py              # CLI 入口
│   ├── services/
│   │   ├── page_detector.py    # 页面状态检测
│   │   ├── page_navigator.py   # 页面导航
│   │   ├── moments_reader.py   # 读取模块
│   │   └── moments_publisher.py # 发布模块
│   └── models/
│       └── easyocr/         # OCR 模型
├── data/
│   ├── moments/            # 任务 JSON
│   ├── media/               # 多媒体文件
│   └── calibration.json     # 校准数据
└── logs/                    # 日志文件
```

## 页面导航流程

### 读取模块导航

```
微信主页 → 底部"我" → 朋友圈入口 → 相册 → 我的朋友圈
```

### 发布模块导航

```
微信主页 → 底部"发现" → 朋友圈 → 相机图标 → 相册选择 → 文件夹 → 发布
```