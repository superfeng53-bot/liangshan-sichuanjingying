"""
调度器：定时 tick，按并发限制从 store 认领队列中的账号，启动 worker 线程。
复制到 <svc>/orchestrator.py，替换 <SVC> 包名，实现 WorkerFactory。
"""
from __future__ import annotations

import threading
import time
from typing import Callable, Optional

from sczjpx_svc.config import QUIET_HOURS_ENABLED
from sczjpx_svc.quiet_hours import (
    effective_queued_at,
    is_learning_allowed,
    quiet_status_message,
)

# 每秒最多启动的新 worker 数（错峰启动，与并发上限正交）
TICK_STARTS_PER_SECOND = 10
# running 超过此秒数无 DB 更新且内存中无 worker → 视为僵尸，自动重排
STALE_RUNNING_SEC = 120.0


class Orchestrator:
    """
    使用方式（在 run_service.py 或 lifespan 中）：
        store = Store(db_path)
        store.startup_recovery()
        orch = Orchestrator(store, worker_factory=lambda acc: AccountWorker(acc, ...))
        orch.start()  # 启动后台 tick 线程
        ...
        orch.stop()
    """

    def __init__(
        self,
        store,                          # Store 实例
        worker_factory: Callable,       # worker_factory(account_dict) -> 有 run_once() 方法的对象
        apply_worker=None,              # [OPTIONAL:申请学分] ApplyWorker 实例；无申请流程时传 None
        tick_interval: float = 3.0,
    ) -> None:
        self._store = store
        self._worker_factory = worker_factory
        self._apply_worker = apply_worker
        self._tick_interval = tick_interval

        self._active = 0
        self._lock = threading.Lock()
        self._start_timestamps: list[float] = []
        self._cancel_events: dict[int, threading.Event] = {}
        self._running_account_ids: set[int] = set()

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._learning_was_allowed = is_learning_allowed()

    # ── 公开 API ──────────────────────────────────────────────────────────────

    @property
    def active_workers(self) -> int:
        return self._active

    def interrupt_account(self, account_id: int) -> None:
        """重学前中断正在运行的 worker 线程。"""
        with self._lock:
            ev = self._cancel_events.get(account_id)
        if ev:
            ev.set()

    def is_cancelled(self, account_id: int) -> bool:
        with self._lock:
            ev = self._cancel_events.get(account_id)
        return bool(ev and ev.is_set())

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="orchestrator")
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    # ── 内部 ──────────────────────────────────────────────────────────────────

    def _loop(self) -> None:
        while self._running:
            try:
                self._tick()
            except Exception:
                pass
            time.sleep(self._tick_interval)

    def _tick(self) -> None:
        now = time.time()
        allowed = (not QUIET_HOURS_ENABLED) or is_learning_allowed()

        if QUIET_HOURS_ENABLED and not allowed:
            if self._learning_was_allowed:
                self._enter_quiet_hours(now)
            self._learning_was_allowed = False
        else:
            self._learning_was_allowed = True

        self._recover_stale_running(now)

        # [OPTIONAL:申请学分] apply worker 不受 paused 影响（继续消化已学待申请的积压）
        if self._apply_worker is not None:
            try:
                self._apply_worker.process_one(now)
            except Exception:
                pass
        # [END OPTIONAL:申请学分]

        if self._store.is_paused():
            return

        if QUIET_HOURS_ENABLED and not allowed:
            return

        limit = self._store.get_concurrency_limit()

        with self._lock:
            self._prune_start_timestamps(now)
            budget = min(
                TICK_STARTS_PER_SECOND - len(self._start_timestamps),
                max(0, limit - self._active),
            )

        for _ in range(budget):
            account = self._store.claim_next_queued(now)
            if not account:
                break
            with self._lock:
                self._start_timestamps.append(now)
                self._active += 1
            threading.Thread(
                target=self._run_account,
                args=(account,),
                daemon=True,
                name=f"worker-{account['id']}",
            ).start()

    def _prune_start_timestamps(self, now: float) -> None:
        cutoff = now - 1.0
        self._start_timestamps = [t for t in self._start_timestamps if t > cutoff]

    def _recover_stale_running(self, now: float) -> None:
        """worker 崩溃/中断后 status 仍停在 running 时自动重排。"""
        with self._lock:
            active_ids = set(self._running_account_ids)
        try:
            running = self._store.list_running_accounts()
        except Exception:
            return
        queued_at = effective_queued_at(now)
        for acc in running:
            acc_id = int(acc["id"])
            if acc_id in active_ids:
                continue
            updated = float(acc.get("updated_at") or 0)
            if now - updated < STALE_RUNNING_SEC:
                continue
            try:
                self._store.recover_stale_running(
                    acc_id,
                    msg="worker 中断，自动重排",
                    queued_at=queued_at,
                )
            except Exception:
                pass

    def _enter_quiet_hours(self, now: float) -> None:
        """进入停学窗口：中断在跑 worker，并把账号排到恢复时刻。"""
        resume_at = effective_queued_at(now)
        msg = quiet_status_message()
        with self._lock:
            active_ids = list(self._running_account_ids)
        for acc_id in active_ids:
            self.interrupt_account(acc_id)
        try:
            running = self._store.list_running_accounts()
        except Exception:
            return
        for acc in running:
            acc_id = int(acc["id"])
            try:
                self._store.update_account(
                    acc_id,
                    status="queued",
                    status_msg=msg,
                    queued_at=resume_at,
                )
                self.interrupt_account(acc_id)
            except Exception:
                pass

    def _run_account(self, account: dict) -> None:
        acc_id = account["id"]
        with self._lock:
            if acc_id in self._running_account_ids:
                self._active -= 1
                try:
                    if (account.get("status") or "") == "running":
                        self._store.update_account_status(
                            acc_id, "queued", "等待当前任务结束",
                        )
                except Exception:
                    pass
                return
            self._running_account_ids.add(acc_id)
        cancel_ev = threading.Event()
        with self._lock:
            self._cancel_events[acc_id] = cancel_ev
        try:
            worker = self._worker_factory(account, cancel_event=cancel_ev)
            worker.run_once()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                self._store.update_account_status(
                    account["id"], "retrying", "orchestrator 异常", retry_delta=1
                )
            except Exception:
                pass
        finally:
            with self._lock:
                self._running_account_ids.discard(acc_id)
                self._cancel_events.pop(acc_id, None)
                self._active -= 1
