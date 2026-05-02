# Data Model: 微信朋友圈模块化

**Feature**: 002-wechat-moments-modules
**Date**: 2026-05-02

## 实体关系图

```
MomentTask (朋友圈任务)
    │
    ├── sequence: int (序号)
    ├── publish_time: datetime (发布时间)
    ├── rich_text: str (富文本内容)
    ├── media_list: List[MediaInfo] (多媒体列表)
    │
    ▼
MediaInfo (多媒体信息)
    ├── type: MediaType (image/video)
    ├── local_path: str (本地存储路径)
    └── remote_name: str (远端文件名)

PageState (页面状态枚举)
    ├── MAIN_HOME (微信主页)
    ├── DISCOVER (发现页)
    ├── ME (我页面)
    ├── ALBUM (相册页面)
    ├── MY_MOMENTS (我的朋友圈)
    ├── DETAIL (详情页面)
    ├── MOMENTS_POST (朋友圈发布页)
    ├── ALBUM_SELECT (相册选择页)
    ├── MEDIA_GALLERY (图片视频页)
    ├── FOLDER (文件夹页)
    └── POST_EDIT (发布编辑页)

TaskFile (任务文件)
    ├── task_id: str (任务唯一标识)
    ├── folder_path: str (文件夹路径)
    ├── media_files: List[str] (媒体文件列表)
    └── status: TaskStatus (pending/published)

CalibrationData (校准数据)
    ├── screen_width: int
    ├── screen_height: int
    ├── nav_tabs: Dict[str, Tuple[int, int]] (导航栏坐标)
    └── sns_entry: Tuple[int, int] (朋友圈入口坐标)
```

## 实体定义

### MomentTask

朋友圈任务，记录从历史朋友圈采集的数据。

| 字段 | 类型 | 说明 | 验证规则 |
|------|------|------|----------|
| sequence | int | 序号 | > 0 |
| publish_time | datetime | 发布时间 | ISO 8601 格式 |
| rich_text | str | 富文本内容 | 最大 2000 字符 |
| media_list | List[MediaInfo] | 多媒体列表 | 可为空 |

### MediaInfo

多媒体文件信息。

| 字段 | 类型 | 说明 | 验证规则 |
|------|------|------|----------|
| type | MediaType | 媒体类型 | enum: image, video |
| local_path | str | 本地存储路径 | 存在且可读 |
| remote_name | str | 远端文件名 | 非空 |

### PageState

页面状态枚举。

```python
class PageState(Enum):
    UNKNOWN = "unknown"            # 未知状态
    MAIN_HOME = "main_home"        # 微信主页：底部导航 微信、通讯录、发现、我
    DISCOVER = "discover"          # 发现页：标题"发现"，列表有"朋友圈"
    ME = "me"                      # 我页面：列表有 服务、收藏、朋友圈
    ALBUM = "album"                # 相册页面：标题"相册"，右上角"我的朋友圈"
    MY_MOMENTS = "my_moments"      # 我的朋友圈：左侧日期标签，右侧内容列表
    DETAIL = "detail"              # 详情页面：标题"详情"
    MOMENTS_POST = "moments_post"  # 朋友圈发布页：右上角相机图标
    ALBUM_SELECT = "album_select"  # 相册选择页：底部 拍摄、从相册选择、取消
    MEDIA_GALLERY = "media_gallery" # 图片视频页：标题"图片和视频"
    FOLDER = "folder"              # 文件夹页：标题为任务ID
    POST_EDIT = "post_edit"        # 发布编辑页：右上角绿色"发表"按钮
```

### StateTransitionValidation

状态转换验证（在 page_navigator.py 中实现）。

合法的状态转换：

| 当前状态 | 允许的目标状态 |
|---------|--------------|
| MAIN_HOME | DISCOVER, ME |
| DISCOVER | MY_MOMENTS, MAIN_HOME |
| ME | ALBUM, MY_MOMENTS, MAIN_HOME |
| ALBUM | MY_MOMENTS, ME |
| MY_MOMENTS | DISCOVER, ALBUM_SELECT, MEDIA_GALLERY, POST_EDIT, ME |
| POST_EDIT | MY_MOMENTS |
| MEDIA_GALLERY | POST_EDIT, ALBUM_SELECT |
| FOLDER | MEDIA_GALLERY |

### MediaManager

媒体文件管理器（在 media_manager.py 中实现）。

| 功能 | 说明 |
|------|------|
| download_media | 从设备下载媒体到本地 |
| incremental_update | 跳过已存在的文件 |
| cleanup_invalid | 删除不在有效任务ID中的文件夹 |
| get_valid_task_ids | 获取有效的任务ID列表 |

### MomentsPublisher

朋友圈发布器（在 moments_publisher.py 中实现）。

| 功能 | 说明 |
|------|------|
| publish | 发布单个任务 |
| navigate_to_publish | 导航到发布页面 |
| select_media | 选择媒体文件 |
| input_text | 输入文本内容 |
| submit | 提交发布 |

### TaskFile

任务文件管理。

| 字段 | 类型 | 说明 | 验证规则 |
|------|------|------|----------|
| task_id | str | 任务唯一标识 | UUID 格式 |
| folder_path | str | 文件夹路径 | 存在 |
| media_files | List[str] | 媒体文件列表 | 非空 |
| status | TaskStatus | 状态 | enum: pending, published |

### CalibrationData

设备校准数据。

| 字段 | 类型 | 说明 |
|------|------|------|
| screen_width | int | 屏幕宽度像素 |
| screen_height | int | 屏幕高度像素 |
| nav_tabs | Dict | 导航栏坐标 {name: (x, y)} |
| sns_entry | Tuple | 朋友圈入口坐标 (x, y) |
| publish_btn | Tuple | 发布按钮坐标 (x, y) |
| timestamp | datetime | 校准时间 |

## JSON 数据格式

### 任务文件 (data/moments/YYYY-MM-DD.json)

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

### 校准文件 (data/calibration.json)

```json
{
  "screen_width": 1440,
  "screen_height": 3200,
  "nav_tabs": {
    "wechat": [360, 3100],
    "contacts": [720, 3100],
    "discover": [1080, 3100],
    "me": [360, 3100]
  },
  "sns_entry": [720, 313],
  "publish_btn": [1224, 384],
  "timestamp": "2026-05-01T10:00:00"
}
```

## 状态转换规则

### 读取模块状态流

```
MAIN_HOME → ME → ALBUM → MY_MOMENTS → DETAIL → (循环) → 采集完成
```

### 发布模块状态流

```
MAIN_HOME → DISCOVER → MOMENTS_POST → ALBUM_SELECT → MEDIA_GALLERY → FOLDER → POST_EDIT → 发布完成
```

### 状态转换矩阵

| 当前状态 | 目标状态 | 操作 |
|---------|---------|------|
| MAIN_HOME | DISCOVER | 点击底部导航"发现" |
| MAIN_HOME | ME | 点击底部导航"我" |
| DISCOVER | MOMENTS_POST | 点击"朋友圈" → 点击相机图标 |
| ME | ALBUM | 点击"朋友圈" |
| ALBUM | MY_MOMENTS | 点击右上角"我的朋友圈" |
| MY_MOMENTS | DETAIL | 点击列表内容 |
| ANY | MAIN_HOME | 首页按钮或BACK键 |