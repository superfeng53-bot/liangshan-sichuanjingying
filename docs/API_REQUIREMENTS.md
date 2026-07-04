# API Requirements — 四川精英人才教育培训中心 (SCZJPX)

## Site profile

- **B — 公需年度型**（`courseList/cat_id/{year}` 年度培训计划；公需 `parent_id=1`）

## Mandatory

- Login / session continuity
- Account / profile info
- Yearly course catalog (`courseList/cat_id/{year}`)
- Per-year course list + purchase / enter learning (`selection.html`)
- Individual course cart + checkout（专业课等付费课，`course_cart_*`）
- Course detail and play context（`coursePreview`）
- Course progress reporting（`reckon_by_time.html`）
- Course exam（`exam/id/{id}` + `submit_exam_answer.html`）

## Optional Selected

- （无）

## Optional Not Selected（B 型默认）

- 学科列表 / 分类列表
- 注册
- 购卡 / 充值（账户页有 `recharge.html`，本阶段不实现）
- Credit application（申请学分）

## Site-Specific Notes

- 公需 `parent_id`：**1**；专业课 `parent_id`：**10**
- 用户目标：**免费课程直接购买后学习** → `selection.html` 已购则跳转播放；未购则创建订单；0 元订单可走 `balancepay.html`
- 付费单科：**购物车** `course_cart_add` → `course_cart_checkout` → `course_pay` → `balancepay` 或 `/home/Payment/getCode/...`
- `report_mode`：标准 / 快速（Phase 5 再接入）

## Phase 2 Domain Plan

- member
- course（yearly list + selection + cart + pay）
- study
- exam
- task / year_runner（Phase 4）
- ~~credit~~（不实现）
- ~~subject list~~（不实现）

## Explicit Skips

| Capability | Reason |
|------------|--------|
| 学科列表 / 分类列表 | B 型按年取课 |
| Credit application | 证书/学时页面为准，无申请队列 |
| course_planner | 无学科 DP |
| recharge | 用户未要求购卡充值 |
