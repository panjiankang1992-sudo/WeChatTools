# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

微信自动发送朋友圈工具。通过 ADB 和 uiautomator2 控制安卓设备上的微信，实现朋友圈内容的自动读取和发布。

**目标平台**: Windows (Android 模拟器/真机通过 USB 控制)
**Python 版本**: 3.x
**主要依赖**: uiautomator2, rapidocr/easyocr (OCR), opencv-python

## 常用命令

```bash
# 设备校准
python main.py calibrate [--force]

# 读取并保存昨日朋友圈
python main.py read

# 发布指定任务 ID 的朋友圈
python main.py publish --task-id <task_id>

# 重发指定日期的朋友圈（默认昨天）
python main.py send [--date YYYY-MM-DD]

# 列出可用的朋友圈日期
python main.py list

# 清理超过 7 天的数据
python main.py clean
```

## Architecture

```
src/
├── main.py              # CLI 入口
├── config.py            # 配置管理（单例模式）
├── models/
│   └── moment.py        # 数据模型: MomentTask, CalibrationData, PageState
├── services/
│   ├── adb.py           # ADB 命令封装
│   ├── ocr.py           # OCR 识别（rapidocr）
│   ├── page_detector.py # 页面状态检测（基于 OCR 关键词匹配）
│   ├── page_navigator.py# 页面导航（基于坐标点击）
│   ├── device_calibration.py  # 设备校准（生成坐标映射）
│   ├── moments_publisher.py   # 朋友圈发布（新实现）
│   ├── moments_service.py      # 朋友圈服务（旧实现）
│   ├── moments_reader.py      # 朋友圈读取
│   └── media_manager.py       # 媒体文件管理
└── utils/
    ├── adb.py           # ADB 工具函数
    ├── config.py        # 配置管理（类方法模式）
    └── logger.py        # 日志封装

data/
├── calibration.json     # 设备校准数据
├── moments/            # 朋友圈任务数据 (YYYY-MM-DD.json)
└── media/              # 媒体文件存储
```

### 核心概念

**PageState 页面状态机** (`models/moment.py`):
- `MAIN_HOME` → `DISCOVER` → `MY_MOMENTS` → `POST_EDIT` 发布流程
- 通过 OCR 识别的关键词匹配页面状态
- 状态转换有合法性验证

**CalibrationData 校准数据**:
- 基于屏幕分辨率的比例坐标计算
- 存储导航栏 tabs、朋友圈入口、发布按钮等坐标
- 分辨率变化时需重新校准

**PageDetector 页面检测**:
- 截图 → OCR 识别 → 关键词匹配 → 状态判定
- 支持多区域 OCR 优化（top_bar, bottom_nav, center 等）
- 有置信度评分和重试机制

**PageNavigator 页面导航**:
- 基于校准坐标执行点击/滑动
- 支持状态检查和异常转换检测
- 内置返回主页、导航到各页面的快捷方法

### 两套配置系统

项目中有两个独立的配置系统，容易混淆：

1. `src/config.py` - 单例模式，用于 main.py CLI
2. `src/utils/config.py` - 类方法模式，用于 services/

两者都支持 `Config.get("key", "default")` 调用方式。

## 开发注意事项

- ADB 截图路径在 Windows 下使用 `/tmp/` 前缀会被转换到临时目录
- OCR 初始化可能失败，PageDetector 有容错处理
- 朋友圈发布流程: 首页→发现→朋友圈→相机图标→相册选择→选择媒体→输入文本→发表
- `src/services/moments_service.py` 是旧实现，`moments_publisher.py` 是新实现
