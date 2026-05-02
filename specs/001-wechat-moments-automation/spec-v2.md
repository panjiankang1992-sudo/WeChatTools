# Feature Specification: 微信朋友圈自动化系统 (v2)

**Feature Branch**: `feature/001-wechat-moments-automation`
**Created**: 2026-05-01
**Updated**: 2026-05-02
**Status**: Draft

---

## 核心功能概述

本系统实现**纯本地**微信朋友圈自动化：
1. **读取**：通过设备坐标点击 + 本地 OCR 识别，自动读取朋友圈内容并保存
2. **存储**：按天存储为 JSON，多媒体文件保存到本地
3. **发送**：根据保存的任务，自动重复发送朋友圈
4. **清理**：自动清理超过 7 天的数据

**重要**：生产环境不使用任何外部 API（如 MiniMax CLI），所有视觉识别使用本地方案。

---

## User Scenarios

### User Story 1 - 设备校准 (Priority: P0)

作为系统，我需要在首次运行或检测到分辨率变化时，自动校准微信界面元素的坐标。

**Acceptance Scenarios**:
1. **Given** 首次连接设备，**When** 执行校准，**Then** 系统自动检测屏幕分辨率并生成校准坐标
2. **Given** 设备分辨率变化，**When** 检测到变化，**Then** 自动重新校准
3. **Given** 校准文件存在，**When** 启动时，**Then** 从配置文件加载坐标

---

### User Story 2 - 朋友圈内容读取与保存 (Priority: P1)

作为系统，我需要每天自动读取朋友圈昨天发送的内容，并将其保存到本地。

**Acceptance Scenarios**:
1. **Given** 设备已连接微信，**When** 执行读取任务，**Then** 自动导航到朋友圈
2. **Given** 在朋友圈页面，**When** 读取内容，**Then** 通过 OCR 识别文字，通过截图保存图片
3. **Given** 内容读取完成，**Then** 生成任务记录，保存到 `data/moments/YYYY-MM-DD.json`
4. **Given** 昨日有 N 条朋友圈，**Then** 生成 N 个任务记录

---

### User Story 3 - 朋友圈自动重发 (Priority: P1)

作为系统，我需要读取已保存的任务并自动执行重发。

**Acceptance Scenarios**:
1. **Given** 已保存前一天的朋友圈任务，**When** 系统执行重发，**Then** 任务中的富文本和多媒体被正确发送
2. **Given** 前一天没有朋友圈记录，**When** 系统查找可用任务，**Then** 自动顺移一天查找更早的任务
3. **Given** 存在 7 天内的任务数据，**When** 执行重发，**Then** 多媒体文件从存储地址正确加载并发送

---

## Data Model

### MomentTask

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| date | string | Yes | 日期，格式 YYYY-MM-DD |
| task_id | string (UUID) | Yes | 唯一标识符 |
| rich_text | string | No | 富文本内容，允许为空 |
| media_list | list[MediaInfo] | No | 多媒体列表 |
| created_at | string (ISO8601) | Yes | 创建时间戳 |

### MediaInfo

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| type | string | Yes | 媒体类型: "image" 或 "video" |
| path | string | Yes | 本地存储路径（绝对路径） |
| size | integer | No | 文件大小（字节） |
| width | integer | No | 图片宽度 |
| height | integer | No | 图片高度 |

### DeviceCalibration

| Field | Type | Description |
|-------|------|-------------|
| screen_width | integer | 屏幕宽度像素 |
| screen_height | integer | 屏幕高度像素 |
| tab_wechat | tuple (x, y) | 底部导航：微信 |
| tab_contacts | tuple (x, y) | 底部导航：通讯录 |
| tab_discover | tuple (x, y) | 底部导航：发现 |
| tab_me | tuple (x, y) | 底部导航：我 |
| sns_entry | tuple (x, y) | 发现页：朋友圈入口 |
| sns_camera | tuple (x, y) | 朋友圈页：相机/发布按钮 |
| timestamp | string | 校准时间戳 |

---

## 存储结构

```
data/
├── calibration.json      # 设备校准数据
└── moments/
    ├── 2026-05-01.json  # 按天存储的任务
    ├── 2026-05-02.json
    └── media/           # 多媒体文件
        ├── 2026-05-01/
        │   ├── img_001.jpg
        │   └── img_002.jpg
        └── 2026-05-02/
            └── video_001.mp4
```

---

## 技术方案

### 1. 设备校准模块

**核心流程**:
1. 连接设备，获取屏幕分辨率
2. 加载已有校准数据（如有）
3. 如分辨率不匹配或无校准数据，执行自动校准
4. 保存校准数据到 `data/calibration.json`

**校准方法**:
- 底部导航栏固定在屏幕底部，4个tab等宽分布
- 公式: `tab_x = screen_width * (index + 0.5) / 4`
- 公式: `tab_y = screen_height - 100` (距底部约100像素)

### 2. 视觉识别方案

**选择**: EasyOCR (本地) + OpenCV 模板匹配

| 方案 | 优点 | 缺点 |
|------|------|------|
| EasyOCR | 纯本地，中文支持好 | 首次需下载模型 |
| OpenCV 模板匹配 | 快速，精确 | 需准备模板图片 |

**混合策略**:
1. 优先使用校准坐标点击
2. 关键操作后使用 OCR 验证页面状态
3. 备用方案：预设固定坐标（基于 1440x3200 屏幕）

### 3. 朋友圈读取流程

```
1. 连接设备 → 校准
2. 启动微信 → 点击发现 → 点击朋友圈
3. 循环读取:
   a. 截图
   b. OCR 识别文字内容
   c. 检测是否有图片，有则保存
   d. 检测时间戳，判断是否为自己发布
   e. 收集到足够数据或滑到底部则停止
4. 保存任务到 JSON
5. 保存多媒体到 media/
```

### 4. 朋友圈发送流程

```
1. 连接设备 → 校准
2. 启动微信 → 点击发现 → 点击朋友圈
3. 点击发布按钮（相机图标）
4. 选择图片/视频（从 media/ 目录）
5. 输入文本内容
6. 点击发送
7. 验证发送成功
```

---

## Edge Cases

| 场景 | 处理方式 |
|------|----------|
| 微信 UI 无法获取 | 使用校准坐标点击，OCR 验证状态 |
| OCR 识别失败 | 记录原始截图，标记为待处理 |
| 多媒体文件不存在 | 跳过该文件，记录警告，继续发送 |
| 磁盘空间不足 | 删除最旧的 media 目录后重试 |
| 设备断开连接 | 重试 3 次，失败则记录错误并退出 |
| 朋友圈无内容 | 记录空任务，不生成文件 |

---

## Success Criteria

| ID | 标准 |
|----|------|
| SC-001 | 设备连接后 5 秒内完成校准 |
| SC-002 | 朋友圈内容读取完整率 >= 95% |
| SC-003 | 单条朋友圈保存时间 < 3 秒 |
| SC-004 | 单条朋友圈发送时间 < 10 秒 |
| SC-005 | 7 天前的数据自动清理 |
| SC-006 | OCR 中文识别准确率 >= 90% |

---

## Dependencies

**纯本地依赖**:
- uiautomator2 (设备控制)
- easyocr (本地 OCR)
- opencv-python (图像处理)
- Pillow (图片处理)

**不依赖**:
- MiniMax CLI / API
- 其他外部云服务
