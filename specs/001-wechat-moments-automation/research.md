# Technical Research: 微信自动发送朋友圈

**Feature**: 微信自动发送朋友圈
**Date**: 2026-05-01
**Status**: Complete

## Research Questions

### Q1: Python 日志轮转最佳方案

**问题**: 需求要求 2MB 触发轮转，保留 10 个文件，保留 7 天。

**调研结果**:

- Python 标准库 `logging.handlers.RotatingFileHandler` 支持 maxBytes 和 backupCount 参数
- 保留天数需要自定义清理逻辑（基于文件修改时间）
- 组合使用 RotatingFileHandler + 定时清理可以实现需求

**Decision**: 使用 `logging.handlers.RotatingFileHandler` 配合自定义清理函数
**Rationale**: 标准库实现，无额外依赖，满足所有轮转需求
**Alternatives considered**:
- loguru: 功能更强但引入新依赖
- 自定义 handler: 工作量大，重复造轮子

---

### Q2: Python 配置管理方案

**问题**: 需求要求 `Config.get("key", "default")` 调用方式。

**调研结果**:

- Python 标准库没有内置的配置管理
- 常见方案：json.loads() 加载配置文件，dict.get() 实现默认值
- 封装一个 Config 类即可满足需求

**Decision**: 自定义 Config 类封装 JSON 加载和 dict.get()
**Rationale**: 需求简单，10 行代码即可实现，无引入依赖必要
**Alternatives considered**:
- configparser: 适合 ini 格式，与 JSON 需求不匹配
- pyyaml: 引入 yaml 依赖，需求无需 yaml 格式
- python-dotenv: 针对环境变量，需求不涉及

---

### Q3: Python 线程池方案

**问题**: 需求要求支持并发异步执行，提供公共调用接口。

**调研结果**:

- Python 标准库 `concurrent.futures.ThreadPoolExecutor` 是最佳选择
- 支持 `submit()` 提交任务，`map()` 批量执行
- 可通过 `as_completed()` 获取结果

**Decision**: 使用 `concurrent.futures.ThreadPoolExecutor`
**Rationale**: 标准库，接口清晰，满足并发需求
**Alternatives considered**:
- threading.Thread: 需要手动管理生命周期
- asyncio: 复杂度高，需求不需要异步 IO
- multiprocessing.Pool: 进程池，需求是 IO 密集型任务

---

### Q4: 微信朋友圈数据获取

**问题**: 微信朋友圈数据如何获取？

**调研结果**:

- 微信没有公开 API
- 常见方案：模拟数据 / 第三方工具 / 企业微信 API
- 需求提到"参照 X:\common\ima_sync\notes\微信自动发送朋友圈.md"，但该文件不可访问

**Decision**: 预留数据获取接口，实际实现使用模拟数据
**Rationale**: 数据获取依赖外部系统，属于集成问题，MVP 阶段可使用模拟数据验证流程
**Alternatives considered**:
- 直接实现完整数据获取: 依赖不可控的外系统
- 使用 ADB 模拟操作: 需要 Android 设备，跨平台复杂

---

### Q5: JSON 文件存储结构

**问题**: 如何组织 JSON 文件存储？

**调研结果**:

- 需求建议按天存储，文件名格式 YYYY-MM-DD.json
- 文件内容为数组，包含当天所有任务
- 超过 7 天自动清理

**Decision**:
- 存储路径: `data/moments/YYYY-MM-DD.json`
- 文件内容: `{"date": "YYYY-MM-DD", "tasks": [...]}`
- 清理策略: 启动时检查，删除 7 天前文件

**Rationale**: 按天命名便于查找和管理，符合直觉
**Alternatives considered**:
- 所有数据放一个文件: 查找和清理困难
- 按月存储: 粒度太粗，不利于精确查找

---

## Summary

所有技术决策均基于 Python 标准库实现，无需引入额外依赖。核心思路：保持简单，避免过度工程化。数据获取接口预留，待外部系统明确后实现。
