# CLI 接口契约

**Feature**: 002-wechat-moments-modules
**Date**: 2026-05-02

## 命令概述

| 命令 | 功能 | 输入 |
|------|------|------|
| `python main.py read [--date YYYY-MM-DD]` | 读取历史朋友圈 | 日期（默认昨天） |
| `python main.py publish --task-id TASK_ID` | 发布指定任务 | 任务ID |
| `python main.py calibrate` | 校准设备 | 无 |
| `python main.py clean` | 清理无效文件 | 无 |

## 命令详细规范

### read 命令

读取指定日期的朋友圈内容。

```bash
python main.py read [--date YYYY-MM-DD]
```

**参数：**
- `--date`: 日期，格式 YYYY-MM-DD，默认昨天

**输出：**
```
✓ 读取完成
  - 日期: 2026-05-01
  - 采集数量: 5 条
  - 保存位置: data/moments/2026-05-01.json
```

**错误码：**
- `E01`: 微信未安装
- `E02`: 校准数据缺失
- `E03`: 页面导航超时
- `E04`: OCR 识别失败

---

### publish 命令

发布指定任务ID的朋友圈。

```bash
python main.py publish --task-id TASK_ID [--task-id TASK_ID...]
```

**参数：**
- `--task-id`: 任务ID，可指定多个

**输出：**
```
✓ 发布完成
  - 任务ID: abc123
  - 状态: 成功
  - 发布时间: 2026-05-02 10:30:00
```

**错误码：**
- `P01`: 任务不存在
- `P02`: 多媒体文件缺失
- `P03`: 发布超时
- `P04`: 页面状态异常

---

### calibrate 命令

校准设备屏幕坐标。

```bash
python main.py calibrate [--force]
```

**参数：**
- `--force`: 强制重新校准

**输出：**
```
✓ 校准完成
  - 屏幕分辨率: 1440x3200
  - 导航栏坐标: {...}
  - 校准时间: 2026-05-02 10:00:00
```

---

### clean 命令

清理无效的多媒体文件夹。

```bash
python main.py clean
```

**输出：**
```
✓ 清理完成
  - 删除文件夹: 3 个
  - 释放空间: 150 MB
```

## 数据文件格式

### 输入: 任务 JSON

```json
{
  "date": "2026-05-01",
  "tasks": [
    {
      "sequence": 1,
      "publish_time": "2026-05-01 14:30:00",
      "rich_text": "今天天气真好",
      "media_list": [
        {
          "type": "image",
          "local_path": "data/media/2026-05-01-001/media_001.jpg",
          "remote_name": "img_001.jpg"
        }
      ]
    }
  ]
}
```

### 输出: 任务 JSON

同输入格式，补充以下字段：

```json
{
  "sequence": 1,
  "publish_time": "2026-05-01 14:30:00",
  "rich_text": "今天天气真好",
  "media_list": [...],
  "status": "published",
  "published_at": "2026-05-02 10:30:00"
}
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `WECHAT_PACKAGE` | 微信包名 | `com.tencent.mm` |
| `MEDIA_DIR` | 多媒体存储目录 | `data/media` |
| `CALIBRATION_FILE` | 校准数据文件 | `data/calibration.json` |