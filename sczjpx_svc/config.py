"""sczjpx_svc 服务级常量 — B 型公需年度，无日配额/申请学分。"""
from __future__ import annotations

DEFAULT_CONCURRENCY = 400
MAX_CONCURRENCY = 400
MIN_CONCURRENCY = 1

TICK_SECONDS = 3
TICK_STARTS_PER_SECOND = 10
RETRY_DELAY_SEC = 60
MAX_RETRY = 5

# B 型无单日学习/申请限制
MAX_LEARN_PER_DAY = 0
MAX_APPLY_PER_DAY = 0

SERVICE_PORT = 17865
SITE_PROFILE = "B"
HAS_CREDIT_APPLY = False
PLATFORM_NAME = "凉山-四川精英"

# 夜间停学（见 quiet_hours.py）
QUIET_HOURS_ENABLED = True
