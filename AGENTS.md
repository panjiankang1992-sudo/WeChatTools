<!-- SPECKIT START -->
For additional context about technologies to be used, project structure,
shell commands, and other important information, read the current plan at:
- specs/001-wechat-moments-automation/plan.md
- specs/001-wechat-moments-automation/research.md
- specs/001-wechat-moments-automation/data-model.md
- specs/001-wechat-moments-automation/quickstart.md
<!-- SPECKIT END -->

## 用户偏好

- **语言**：中文（所有回复使用中文）
- 使用 oh-my-opencode 多代理模式，所有子代理回复和规划必须使用简体中文
- 优先使用异步 sub-agents 处理并行任务

---

## 项目概述

这是一个基于 **Speckit SDD (Spec-Driven Development)** 工作流的 Python 项目。
核心代码在 `main.py`（当前为示例代码），功能开发遵循 specify → plan → tasks → implement 流程。

---

## Speckit 工作流命令

| 命令 | 作用 | 关键产物 |
|------|------|----------|
| `/speckit.specify` | 创建功能规格说明书 | `specs/XXX/spec.md` |
| `/speckit.plan` | 生成技术实现计划 | `plan.md`, `research.md` |
| `/speckit.tasks` | 生成可执行任务列表 | `tasks.md` |
| `/speckit.implement` | 按任务列表实现功能 | 源代码文件 |
| `/speckit.checklist` | 生成检查清单 | `checklists/*.md` |
| `/speckit.analyze` | 跨 artifact 一致性分析 | 分析报告 |

**工作流顺序**：`specify` → `plan` → `tasks` → `implement`

---

## Git 分支策略

- `before_specify` hook 自动创建 feature branch（`speckit.git.feature`）
- 所有 phase 前后都有 auto-commit hooks（`speckit.git.commit`）
- 分支名与 spec 目录名相互独立

---

## 关键脚本

```powershell
# 检查前置条件（plan 阶段）
.\.specify\scripts\powershell\check-prerequisites.ps1 -Json

# 检查前置条件（implement 阶段，需 tasks.md）
.\.specify\scripts\powershell\check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks
```

---

## 文件结构约定

| 路径 | 说明 |
|------|------|
| `specs/XXX/spec.md` | 功能规格文档 |
| `specs/XXX/plan.md` | 实现计划 |
| `specs/XXX/tasks.md` | 任务清单 |
| `specs/XXX/research.md` | 技术调研 |
| `specs/XXX/data-model.md` | 数据模型 |
| `specs/XXX/contracts/` | 接口契约 |
| `specs/XXX/checklists/` | 检查清单 |
| `.specify/extensions.yml` | Hook 配置 |

---

## 实现阶段任务格式

任务必须严格遵循格式：
```
- [ ] T001 [P] [US1] 描述 @ 文件路径
```
- `[P]` = 可并行执行
- `[US1]` = 属于用户故事 1
- 完成后标记为 `[X]`

---

## 平台注意事项

- Windows 系统（PowerShell）
- OpenCode 配置：`C:\Users\yuyutian\.config\opencode\AGENTS.md`
- 本地 OpenCode 包：`D:\MyCode\WeChatTools\.opencode\`
