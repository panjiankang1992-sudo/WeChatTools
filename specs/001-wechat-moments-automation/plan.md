# Implementation Plan: 微信自动发送朋友圈

**Branch**: `feature/001-wechat-moments-automation` | **Date**: 2026-05-01 | **Spec**: [spec.md](./spec.md)

## Summary

实现微信朋友圈自动采集和重发系统。核心功能：1）每日自动读取并保存朋友圈内容；2）按日期重发历史朋友圈；3）全局公共组件（日志/配置/线程池）。技术方案：Python 标准库实现，JSON 文件存储，简洁的 CLI 接口。

## Technical Context

**Language/Version**: Python 3.x
**Primary Dependencies**: Python 标准库 (logging, json, pathlib, threading, uuid, time, shutil, glob)
**Storage**: JSON 文件 (本地文件系统)，按天存储于 `data/moments/` 目录
**Testing**: pytest (可选，非强制)
**Target Platform**: Windows/Linux 跨平台
**Project Type**: CLI 工具 / 工具库
**Performance Goals**: 支持 10 个并发任务，配置读取 <10ms
**Constraints**: 不引入额外第三方依赖
**Scale/Scope**: 单用户场景，数据量小

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原则 | 状态 | 说明 |
|------|------|------|
| I. SDD | ✓ PASS | 遵循 specify → plan → tasks → implement 工作流 |
| II. Chinese First | ✓ PASS | 所有文档使用简体中文 |
| III. Multi-Agent | ✓ PASS | 单一开发者场景，无需复杂代理编排 |
| IV. MVP | ✓ PASS | 先实现核心功能，日志/配置/线程池为基础公共组件 |
| V. Quality Gates | ✓ PASS | 实现前通过 checklist 验证 |

## Project Structure

### Documentation (this feature)

```text
specs/001-wechat-moments-automation/
├── plan.md              # 本文件
├── research.md          # 技术调研 (Phase 0 输出)
├── data-model.md        # 数据模型 (Phase 1 输出)
├── quickstart.md        # 快速入门 (Phase 1 输出)
├── contracts/           # 接口契约 (Phase 1 输出)
└── tasks.md             # 任务清单 (由 /speckit.tasks 生成)
```

### Source Code (repository root)

```text
WeChatTools/
├── main.py              # CLI 入口 / 主程序
├── config.json          # 应用配置文件
├── utils/
│   ├── __init__.py
│   ├── logger.py        # 全局日志组件
│   ├── config.py        # 配置读取组件
│   └── threadpool.py    # 线程池组件
├── services/
│   ├── __init__.py
│   ├── moments.py       # 朋友圈读取服务
│   └── scheduler.py      # 定时任务调度
├── data/
│   └── moments/         # 朋友圈数据存储目录 (YYYY-MM-DD.json)
└── log/                 # 日志输出目录
```

**Structure Decision**: 采用单项目结构，按功能分层：utils（公共组件）/ services（业务服务）/ data（数据存储）/ log（日志输出）。

## Phase 0: Research

### 技术决策

| 决策项 | 选择 | 理由 | 备选方案 |
|--------|------|------|----------|
| 日志框架 | Python logging + 自定义 RotatingFileHandler | 标准库无依赖，满足 2MB 轮转需求 | loguru (引入依赖) |
| 配置存储 | JSON 文件 | 需求简单，无需引入 yaml 依赖 | yaml (引入依赖) |
| 线程池 | concurrent.futures.ThreadPoolExecutor | 标准库，支持并发任务提交 | asyncio (复杂度高) |
| 定时任务 | time.sleep + while 循环 | 需求简单，无需 APScheduler | schedule (引入依赖) |
| JSON 存储 | 按天命名文件 | 便于查找和清理过期数据 | SQLite (过度设计) |

## Phase 1: Design

### data-model.md

**MomentTask** (朋友圈任务)
| 字段 | 类型 | 说明 |
|------|------|------|
| date | string | 日期，格式 YYYY-MM-DD |
| task_id | string | UUID，唯一标识 |
| rich_text | string | 富文本内容 |
| media_list | list[MediaInfo] | 多媒体列表 |

**MediaInfo** (多媒体信息)
| 字段 | 类型 | 说明 |
|------|------|------|
| type | string | "image" 或 "video" |
| path | string | 相对路径（相对于项目根目录） |

### contracts/

**CLI 接口契约**
```text
用法: python main.py <command> [options]

命令:
  read              读取并保存昨日朋友圈
  send <date>       重发指定日期的朋友圈 (默认昨天)
  list              列出可用日期的朋友圈
  clean             清理超过7天的数据

选项:
  --date YYYY-MM-DD  指定日期 (用于 send 命令)
  --config PATH     配置文件路径 (默认 config.json)
```

### quickstart.md

**快速开始**
```bash
# 1. 初始化配置
cp config.example.json config.json
# 编辑 config.json 设置微信数据源等

# 2. 读取昨日朋友圈
python main.py read

# 3. 重发朋友圈
python main.py send

# 4. 查看可用历史
python main.py list
```

## Complexity Tracking

> 无复杂度违规，无需追踪

## Implementation Notes

### MVP 范围 (User Story 1 & 2 优先)

1. **核心模块** (P1):
   - `utils/logger.py` - 日志组件
   - `utils/config.py` - 配置组件
   - `services/moments.py` - 朋友圈读取/发送
   - `main.py` - CLI 入口

2. **公共组件** (P2):
   - `utils/threadpool.py` - 线程池
   - `services/scheduler.py` - 定时调度

3. **工具脚本** (P3):
   - 数据清理脚本
   - 配置文件生成脚本
