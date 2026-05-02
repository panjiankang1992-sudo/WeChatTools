# Data Model: 微信自动发送朋友圈

**Feature**: 微信自动发送朋友圈
**Date**: 2026-05-01

## Entity Overview

```
┌─────────────────┐       ┌─────────────────┐
│   MomentTask    │──────▶│   MediaInfo     │
│  (朋友圈任务)    │  1:N  │  (多媒体信息)    │
└─────────────────┘       └─────────────────┘
```

## Entities

### MomentTask

朋友圈任务实体。

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| date | string | Yes | 日期，格式 YYYY-MM-DD |
| task_id | string (UUID) | Yes | 唯一标识符 |
| rich_text | string | No | 富文本内容，允许为空 |
| media_list | list[MediaInfo] | No | 多媒体列表，允许为空 |
| created_at | string (ISO8601) | Yes | 创建时间戳 |

**Validation Rules**:
- `date`: 必须是有效的 YYYY-MM-DD 格式
- `task_id`: 必须是有效的 UUID v4 格式
- `rich_text`: 最大长度 2000 字符
- `media_list`: 最多 9 个媒体（朋友圈限制）

**State Transitions**: N/A (静态数据，无状态机)

---

### MediaInfo

多媒体信息实体。

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| type | string | Yes | 媒体类型: "image" 或 "video" |
| path | string | Yes | 存储路径，相对于项目根目录 |
| size | integer | No | 文件大小（字节） |
| width | integer | No | 图片宽度（仅图片） |
| height | integer | No | 图片高度（仅图片） |

**Validation Rules**:
- `type`: 枚举值，只能是 "image" 或 "video"
- `path`: 必须是有效的文件路径，文件必须存在
- `size`: 正整数

**State Transitions**: N/A

---

## Storage Schema

### File: data/moments/YYYY-MM-DD.json

```json
{
  "date": "2026-05-01",
  "tasks": [
    {
      "task_id": "550e8400-e29b-41d4-a716-446655440000",
      "rich_text": "今天天气真好！",
      "media_list": [
        {
          "type": "image",
          "path": "data/media/img_001.jpg",
          "size": 102400,
          "width": 1920,
          "height": 1080
        }
      ],
      "created_at": "2026-05-01T10:30:00+08:00"
    }
  ]
}
```

---

## Key Operations

### Save Moment Task

1. 生成 UUID 作为 task_id
2. 收集 rich_text 和 media_list
3. 读取或创建当日 JSON 文件
4. 追加任务到 tasks 数组
5. 写回文件（原子操作）

### Load Moment Tasks

1. 根据日期查找对应的 JSON 文件
2. 解析 JSON 内容
3. 验证所有任务数据完整性
4. 返回任务列表

### Find Available Task (with fallback)

1. 尝试加载指定日期的任务
2. 如果文件不存在或无任务，顺移一天
3. 最多回溯 7 天
4. 返回第一个找到的任务，或 None

---

## Cleanup Rules

- 启动时自动清理超过 7 天的 JSON 文件
- 清理时同时清理对应的 media 目录（如果目录为空）
- 日志记录清理操作

---

## Constraints from Success Criteria

| SC | Constraint |
|----|------------|
| SC-002 | JSON 文件必须可正确解析，包含所有必需字段 |
| SC-003 | 单条重发操作 5 秒内完成 |
| SC-006 | 超过 7 天的数据必须被清理 |
