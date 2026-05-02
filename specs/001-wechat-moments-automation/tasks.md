# Tasks: 微信自动发送朋友圈

**Input**: Design documents from `/specs/001-wechat-moments-automation/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create directory structure: utils/, services/, data/moments/, log/
- [x] T002 [P] Create utils/__init__.py and services/__init__.py
- [x] T003 [P] Create config.example.json with default configuration

---

## Phase 2: Foundational (公共组件 - US3)

**Purpose**: Core infrastructure that MUST be complete before user stories can use it

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 Implement global logging component in utils/logger.py
- [x] T005 [P] Implement configuration management in utils/config.py
- [x] T006 [P] Implement thread pool component in utils/threadpool.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - 朋友圈内容读取与保存 (Priority: P1) 🎯 MVP

**Goal**: 实现朋友圈数据读取和本地保存功能

**Independent Test**: 模拟朋友圈数据源，验证数据被正确解析并保存为 JSON 格式

### Implementation for User Story 1

- [x] T007 [US1] Implement moments service in services/moments.py (save/read/tasks)
- [x] T008 [US1] Implement CLI read command in main.py (python main.py read)
- [x] T009 [US1] Implement data directory auto-creation on startup
- [x] T010 [US1] Add logging for moments save operations in services/moments.py

**Checkpoint**: User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - 朋友圈自动重发 (Priority: P2)

**Goal**: 实现从历史数据重发朋友圈功能

**Independent Test**: 注入已保存的任务数据，验证重发流程正确执行

### Implementation for User Story 2

- [x] T011 [US2] Implement send functionality in services/moments.py (send_by_date, find_available)
- [x] T012 [US2] Implement CLI send command in main.py (python main.py send)
- [x] T013 [US2] Implement CLI list command in main.py (python main.py list)
- [x] T014 [US2] Add media file existence validation before send

**Checkpoint**: User Story 2 should be fully functional

---

## Phase 5: User Story 3 - 全局公共组件扩展 (Priority: P3)

**Goal**: 完成线程池和调度器组件

**Independent Test**: 独立测试线程池执行和调度功能

### Implementation for User Story 3

- [x] T015 [US3] Implement scheduler service in services/scheduler.py
- [x] T016 [US3] Implement auto-cleanup for data older than 7 days
- [x] T017 [US3] Implement CLI clean command in main.py (python main.py clean)

**Checkpoint**: User Story 3 should be fully functional

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T018 [P] Add error handling and edge case management
- [x] T019 [P] Add input validation for date format and UUID
- [x] T020 [P] Verify all CLI commands work with --help option
- [x] T021 Run quickstart.md validation to ensure documentation matches implementation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-5)**: All depend on Foundational phase completion
  - US1 (P1) first - core MVP
  - US2 (P2) second - depends on US1 data save format
  - US3 (P3) third - independent but shares infrastructure
- **Polish (Phase 6)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Uses US1's data format
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent but needs logger/config

### Within Each User Story

- Foundational tasks: logger → config → threadpool (can parallelize T004, T005, T006)
- US1: moments service → CLI commands
- US2: send functionality → list command
- US3: scheduler → cleanup → clean command

### Parallel Opportunities

- Phase 1: T002, T003 can run in parallel
- Phase 2: T004, T005, T006 can run in parallel
- Phase 6: T018, T019, T020 can run in parallel

---

## Implementation Summary

### 已完成的源文件

```
WeChatTools/
├── main.py              # CLI 入口 (T008, T012, T013, T017)
├── config.example.json  # 配置文件模板 (T003)
├── utils/
│   ├── __init__.py
│   ├── logger.py        # 日志组件 (T004)
│   ├── config.py        # 配置组件 (T005)
│   └── threadpool.py   # 线程池组件 (T006)
├── services/
│   ├── __init__.py
│   ├── moments.py      # 朋友圈服务 (T007, T009, T010, T011, T014)
│   └── scheduler.py     # 调度服务 (T015, T016)
├── data/moments/        # 数据存储目录
└── log/                # 日志目录
```

### CLI 命令验证

- [x] `python main.py --help` - 正常工作
- [x] `python main.py read` - 正常工作
- [x] `python main.py send` - 正常工作
- [x] `python main.py list` - 正常工作
- [x] `python main.py clean` - 正常工作

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing (if tests requested)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
