# Tasks: 微信朋友圈模块化

**Input**: Design documents from `/specs/002-wechat-moments-modules/`
**Prerequisites**: plan.md, spec.md (required), research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create page detector module in src/services/page_detector.py
- [X] T002 Create page navigator module in src/services/page_navigator.py
- [X] T003 [P] Create ADB wrapper module in src/utils/adb.py
- [X] T004 [P] Create data models in src/models/moment.py (MomentTask, MediaInfo, PageState, TaskFile)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Setup EasyOCR model path configuration in src/services/ocr.py
- [X] T006 Implement device calibration loading in src/services/device_calibration.py
- [X] T007 [P] Create CLI argument parsing in src/main.py (read, publish, calibrate, clean commands)
- [X] T008 [P] Implement page state detection algorithm in src/services/page_detector.py (OCR + keyword matching)
- [X] T009 Implement coordinate-based navigation in src/services/page_navigator.py

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - 读取历史朋友圈 (Priority: P1) 🎯 MVP

**Goal**: 按照指定日期读取微信朋友圈内容，保存为任务列表

**Independent Test**: 执行 read 命令，验证 data/moments/YYYY-MM-DD.json 包含正确的任务数据

### Implementation for User Story 1

- [X] T010 [US1] Create moments reader service in src/services/moments_reader.py
- [X] T011 [US1] Implement navigation to "我的朋友圈" path (首页→我→朋友圈→相册→我的朋友圈)
- [X] T012 [US1] Implement date-based scroll and stop logic (left-side date labels)
- [X] T013 [US1] Implement content extraction (rich text via OCR, media via long-press save)
- [X] T014 [US1] Implement task list saving to data/moments/YYYY-MM-DD.json
- [X] T015 [US1] Integrate page detector for state validation during navigation
- [X] T016 [US1] Add error handling for navigation timeout and OCR failure

**Checkpoint**: User Story 1 should be fully functional - can run `python src/main.py read --date 2026-05-01` and get valid JSON output

---

## Phase 4: User Story 2 - 发布朋友圈 (Priority: P2)

**Goal**: 根据任务列表自动发布朋友圈，支持多媒体内容

**Independent Test**: 注入任务数据，执行 publish 命令，验证朋友圈成功发布

### Implementation for User Story 2

- [ ] T017 [US2] Create media manager service in src/services/media_manager.py
- [ ] T018 [US2] Implement media download via ADB (DCIM/WeChatTask/{task_id}/)
- [ ] T019 [US2] Implement incremental update (skip if filename exists)
- [ ] T020 [US2] Implement file cleanup (remove folders not in valid task IDs)
- [ ] T021 [US2] Create moments publisher service in src/services/moments_publisher.py
- [ ] T022 [US2] Implement publish navigation (首页→发现→朋友圈→相机→相册选择→文件夹→媒体→文本→发表)
- [ ] T023 [US2] Implement state recovery (detect current state, resume from right place)
- [ ] T024 [US2] Integrate with page detector for state validation
- [ ] T025 [US2] Add task status tracking (published_at timestamp)

**Checkpoint**: User Story 2 should be fully functional - can run `python src/main.py publish --task-id XXX` and see content posted

---

## Phase 5: User Story 3 - 页面状态自动检测 (Priority: P3)

**Goal**: 提供通用的页面状态检测能力，支持中断恢复

**Independent Test**: 提供不同页面的截图，验证状态识别准确率 ≥ 95%

### Implementation for User Story 3

- [ ] T026 [US3] Define page state enum in src/models/moment.py (PageState)
- [ ] T027 [US3] Define state keywords mapping in src/services/page_detector.py
- [ ] T028 [US3] Implement screenshot capture in src/utils/adb.py
- [ ] T029 [US3] Implement multi-region OCR for efficiency (crop to relevant areas)
- [ ] T030 [US3] Add confidence scoring to OCR results
- [ ] T031 [US3] Implement retry logic (wait 2s, max 3 retries)
- [ ] T032 [US3] Add state transition validation in page_navigator.py

**Checkpoint**: User Story 3 enhances reliability - system should handle navigation errors gracefully

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T033 [P] Update data-model.md with implementation details
- [ ] T034 [P] Update quickstart.md with actual usage examples
- [ ] T035 Add logging to all services for debugging
- [ ] T036 Add config management for WeChat package names
- [ ] T037 Run quickstart.md validation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - US1 and US2 can proceed in parallel after Phase 2
  - US3 (page detection) can be worked on independently but integrates with both US1 and US2
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent of US1 but shares infrastructure
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Supports both US1 and US2

### Within Each User Story

- Core services before integration
- Story complete before moving to next priority

---

## Parallel Opportunities

- T001, T002, T003, T004 can run in parallel (different files)
- T007, T008, T009 can run in parallel (different modules)
- T018, T019, T020 can run in parallel (media manager sub-features)
- T026, T027, T028 can run in parallel (page detection components)

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test `python src/main.py read` independently
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

---

## File Structure (Target)

```text
src/
├── main.py                    # CLI 入口 (T007)
├── models/
│   └── moment.py             # 数据模型 (T004)
├── services/
│   ├── page_detector.py      # 页面状态检测 (T001, T008)
│   ├── page_navigator.py     # 页面导航 (T002, T009)
│   ├── moments_reader.py      # US1: 读取朋友圈 (T010-T016)
│   ├── moments_publisher.py  # US2: 发布朋友圈 (T021-T025)
│   ├── media_manager.py      # US2: 媒体管理 (T017-T020)
│   └── ocr.py               # OCR 引擎 (T005)
└── utils/
    └── adb.py                # ADB 封装 (T003, T028)
```

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently