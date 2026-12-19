"""Lost-update race condition demo, run with real threads and DB connections.

Each worker thread deposits ``amount`` into the same wallet once per round.

* unsafe : read the balance, wait until every worker has read, then write
           ``old_balance + amount``. All workers read the same old value, so
           all but one deposit per round is lost. A ``threading.Barrier`` makes
           the bad interleaving happen every time instead of "sometimes".
* atomic : ``UPDATE ... SET balance = balance + amount`` via an F() expression.
           The database does the read and write in one statement: correct on
           SQLite and PostgreSQL.
* lock   : ``select_for_update()`` inside ``transaction.atomic()``. PostgreSQL
           takes a row lock so other workers wait for the commit. SQLite has no
           row locks and Django ignores select_for_update() there, so this mode
           is refused on SQLite (see RowLockingUnsupported).
"""

import threading
import time
from dataclasses import dataclass, field

from django.db import OperationalError, connection, connections, transaction
from django.db.models import F

from .models import RaceDemoWallet

MODES = ("unsafe", "atomic", "lock")
MAX_WORKERS = 20
MAX_ROUNDS = 100
MAX_AMOUNT = 1_000_000

LOCK_RETRY_ATTEMPTS = 40
LOCK_RETRY_DELAY = 0.025  # seconds; grows linearly per attempt


class RowLockingUnsupported(Exception):
    """Raised for mode='lock' on a database without row-level locks."""


@dataclass
class RaceResult:
    mode: str
    vendor: str
    workers: int
    rounds: int
    amount: int
    expected: int = 0
    final: int | None = None
    lock_retries: int = 0
    errors: list = field(default_factory=list)
    timed_out: bool = False
    duration: float = 0.0
    run_id: str = ""
    kept: bool = False

    @property
    def lost_deposits(self):
        if self.final is None or self.amount == 0:
            return None
        return (self.expected - self.final) // self.amount

    @property
    def completed(self):
        return not self.errors and not self.timed_out and self.final is not None


def _is_lock_error(exc):
    message = str(exc).lower()
    return "locked" in message or "busy" in message


class _Counter:
    def __init__(self):
        self._lock = threading.Lock()
        self.value = 0

    def add(self, n=1):
        with self._lock:
            self.value += n


def _with_lock_retry(func, retries):
    """Run ``func``; retry when SQLite reports 'database is locked'.

    SQLite allows one writer at a time. A second writer waits for the busy
    timeout and then raises OperationalError. Retrying a single statement is a
    safe, explicit way to handle that. Other errors are re-raised.
    """
    for attempt in range(1, LOCK_RETRY_ATTEMPTS + 1):
        try:
            return func()
        except OperationalError as exc:
            if not _is_lock_error(exc) or attempt == LOCK_RETRY_ATTEMPTS:
                raise
            retries.add()
            time.sleep(LOCK_RETRY_DELAY * attempt)
    return None  # pragma: no cover


def run_race(
    mode,
    workers=5,
    rounds=1,
    amount=100,
    barrier_timeout=10.0,
    join_timeout=60.0,
    keep=False,
):
    """Run the demo and return a RaceResult. Always cleans up unless keep=True."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if not 2 <= workers <= MAX_WORKERS:
        raise ValueError(f"workers must be between 2 and {MAX_WORKERS}")
    if not 1 <= rounds <= MAX_ROUNDS:
        raise ValueError(f"rounds must be between 1 and {MAX_ROUNDS}")
    if not 1 <= amount <= MAX_AMOUNT:
        raise ValueError(f"amount must be between 1 and {MAX_AMOUNT}")

    vendor = connection.vendor
    if mode == "lock" and not connection.features.has_select_for_update:
        raise RowLockingUnsupported(
            f"{vendor} has no row-level locking; select_for_update() would be "
            "silently ignored, so the 'lock' demonstration is skipped."
        )

    result = RaceResult(mode, vendor, workers, rounds, amount)
    result.expected = workers * rounds * amount
    wallet = RaceDemoWallet.objects.create(balance=0)
    result.run_id = str(wallet.run_id)

    barrier = threading.Barrier(workers)
    retries = _Counter()
    errors = []
    errors_lock = threading.Lock()

    def record_error(worker, exc):
        with errors_lock:
            errors.append(f"worker {worker}: {exc.__class__.__name__}: {exc}")
        # Release everyone still waiting so no thread hangs on the barrier.
        barrier.abort()

    def deposit_unsafe():
        barrier.wait(timeout=barrier_timeout)      # start the round together
        seen = _with_lock_retry(
            lambda: RaceDemoWallet.objects.values_list("balance", flat=True).get(pk=wallet.pk),
            retries,
        )
        barrier.wait(timeout=barrier_timeout)      # everyone has read the same value
        _with_lock_retry(
            lambda: RaceDemoWallet.objects.filter(pk=wallet.pk).update(balance=seen + amount),
            retries,
        )

    def deposit_atomic():
        barrier.wait(timeout=barrier_timeout)
        _with_lock_retry(
            lambda: RaceDemoWallet.objects.filter(pk=wallet.pk).update(
                balance=F("balance") + amount
            ),
            retries,
        )

    def deposit_locked():
        barrier.wait(timeout=barrier_timeout)

        def locked_update():
            with transaction.atomic():
                row = RaceDemoWallet.objects.select_for_update().get(pk=wallet.pk)
                row.balance += amount
                row.save(update_fields=["balance"])

        _with_lock_retry(locked_update, retries)

    step = {"unsafe": deposit_unsafe, "atomic": deposit_atomic, "lock": deposit_locked}[mode]

    def worker(number):
        try:
            for _ in range(rounds):
                step()
        except threading.BrokenBarrierError as exc:
            # Either a barrier timed out or another worker failed and aborted it.
            record_error(number, exc if str(exc) else threading.BrokenBarrierError("barrier broken or timed out"))
        except Exception as exc:  # noqa: BLE001 - reported to the user, never swallowed
            record_error(number, exc)
        finally:
            # Each thread has its own DB connection; always close it.
            connections.close_all()

    threads = [
        threading.Thread(target=worker, args=(n,), name=f"race-worker-{n}", daemon=True)
        for n in range(1, workers + 1)
    ]
    started = time.monotonic()
    try:
        for thread in threads:
            thread.start()
        deadline = started + join_timeout
        for thread in threads:
            thread.join(timeout=max(deadline - time.monotonic(), 0))
        if any(thread.is_alive() for thread in threads):
            result.timed_out = True
            barrier.abort()
            for thread in threads:
                thread.join(timeout=2)
        result.duration = time.monotonic() - started
        result.lock_retries = retries.value
        result.errors = errors
        result.final = RaceDemoWallet.objects.values_list("balance", flat=True).get(pk=wallet.pk)
    finally:
        if keep:
            result.kept = True
        else:
            RaceDemoWallet.objects.filter(pk=wallet.pk).delete()
    return result
