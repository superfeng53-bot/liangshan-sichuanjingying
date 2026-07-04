"""夜间停学窗口：21:55–08:10 不跑课，08:10–09:00 随机恢复。"""
from __future__ import annotations

import datetime as dt
import random
import time

# 21:55 起至次日 08:10 为硬性停学
QUIET_START = dt.time(21, 55)
QUIET_END = dt.time(8, 10)
# 08:10–09:00 内随机挑选恢复时刻
RESUME_WINDOW_END = dt.time(9, 0)
RESUME_WINDOW_SECONDS = int(
    (dt.datetime.combine(dt.date.today(), RESUME_WINDOW_END)
     - dt.datetime.combine(dt.date.today(), QUIET_END)).total_seconds()
)


def daily_resume_at(date: dt.date) -> dt.datetime:
    """给定日期，返回当日 08:10–09:00 内的随机恢复时刻（同日复用）。"""
    rng = random.Random(f"{date.isoformat()}:sczjpx_quiet_resume")
    offset = rng.randint(0, max(0, RESUME_WINDOW_SECONDS - 1))
    base = dt.datetime.combine(date, QUIET_END)
    return base + dt.timedelta(seconds=offset)


def is_learning_allowed(at: dt.datetime | None = None) -> bool:
    now = at or dt.datetime.now()
    t = now.time()

    if RESUME_WINDOW_END <= t < QUIET_START:
        return True

    if t >= QUIET_START or t < QUIET_END:
        return False

    return now >= daily_resume_at(now.date())


def next_learning_time(at: dt.datetime | None = None) -> dt.datetime:
    """返回不早于 `at` 的下一个允许开跑时刻。"""
    now = at or dt.datetime.now()
    if is_learning_allowed(now):
        return now

    t = now.time()
    if t >= QUIET_START:
        return daily_resume_at(now.date() + dt.timedelta(days=1))

    if t < QUIET_END:
        return daily_resume_at(now.date())

    resume_at = daily_resume_at(now.date())
    if now < resume_at:
        return resume_at
    return now


def next_learning_timestamp(at: dt.datetime | None = None) -> float:
    return next_learning_time(at).timestamp()


def effective_queued_at(preferred: float | None = None) -> float:
    """合并期望排队时间与停学窗口，取较晚者。"""
    base = preferred if preferred is not None else time.time()
    resume = next_learning_timestamp(dt.datetime.fromtimestamp(base))
    return max(base, resume)


def quiet_status_message(at: dt.datetime | None = None) -> str:
    resume = next_learning_time(at)
    return f"夜间停学，{resume.strftime('%m-%d %H:%M')} 后恢复"
