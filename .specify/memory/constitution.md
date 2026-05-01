<!--
Sync Impact Report:
- Version change: N/A → 1.0.0 (initial creation)
- Modified principles: None (all new)
- Added sections: Core Principles (5), Development Workflow, Governance
- Removed sections: None
- Templates requiring updates: None
- Follow-up TODOs: None
-->

# WeChatTools Constitution

## Core Principles

### I. Spec-Driven Development (SDD)

所有功能开发必须遵循 Speckit 工作流：specify → plan → tasks → implement → checklist → analyze。未经 spec 阶段不得直接实现功能。工作流中的每个 gate 都必须通过才能进入下一阶段。

### II. Chinese Language First

所有 Agent 回复和规划文档必须使用简体中文。代码注释和文档使用中文。确保团队成员（无论语言背景）都能理解。

### III. Multi-Agent Orchestration

优先使用异步 sub-agents 处理并行任务。复杂调研任务委托给专门的 librarian/explore agents。保留 session_id 以实现多轮对话连续性。

### IV. Minimal Viable Product

功能实现遵循 MVP 原则：先完成核心功能，再迭代优化。spec 阶段明确界定 MVP 边界和扩展点。避免过度工程化。

### V. Quality Gates

实现前必须通过 checklists 验证。spec 和 plan 阶段有强制 review gate。TDD 仅为建议，不强制要求测试先行。

## Development Workflow

### Speckit SDD 工作流

| 命令 | 作用 | 关键产物 |
|------|------|----------|
| `/speckit.specify` | 创建功能规格说明书 | `specs/XXX/spec.md` |
| `/speckit.plan` | 生成技术实现计划 | `plan.md`, `research.md` |
| `/speckit.tasks` | 生成可执行任务列表 | `tasks.md` |
| `/speckit.implement` | 按任务列表实现功能 | 源代码文件 |
| `/speckit.checklist` | 生成检查清单 | `checklists/*.md` |

### Git 分支策略

- `before_specify` hook 自动创建 feature branch
- 所有 phase 前后都有 auto-commit hooks
- 分支名与 spec 目录名相互独立

## Governance

所有 PR/reviews 必须验证与本宪法的一致性。宪法条款优先于其他实践惯例。修订需要文档化、审批和迁移计划。

**版本号遵循语义化版本：**
- MAJOR：向后不兼容的治理/原则移除或重新定义
- MINOR：新增原则/章节或实质性扩展指导
- PATCH：澄清、措辞、笔误修复

**Version**: 1.0.0 | **Ratified**: 2026-05-01 | **Last Amended**: 2026-05-01