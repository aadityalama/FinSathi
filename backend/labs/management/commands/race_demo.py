from django.core.management.base import BaseCommand, CommandError

from core.safety import ensure_development_environment
from labs.services import (
    MAX_AMOUNT,
    MAX_ROUNDS,
    MAX_WORKERS,
    MODES,
    RowLockingUnsupported,
    run_race,
)

EXPLANATIONS = {
    "unsafe": (
        "Each worker READS the balance, waits until all workers have read, then "
        "WRITES old_balance + amount. They all read the same old value, so their "
        "writes overwrite each other: classic lost update."
    ),
    "atomic": (
        "Each worker runs one statement: UPDATE ... SET balance = balance + amount "
        "(Django F() expression). The database reads and writes in one step, so "
        "no deposit can be lost."
    ),
    "lock": (
        "Each worker opens a transaction and runs SELECT ... FOR UPDATE "
        "(select_for_update()). The database locks the row; other workers wait "
        "until the first one commits, then read the new balance."
    ),
}

SQLITE_NOTE = (
    "SQLite note: SQLite locks the whole database file for writing, not single "
    "rows. Only one writer runs at a time; others wait for the busy timeout and "
    "may get 'database is locked' (this demo retries those explicitly). Django "
    "ignores select_for_update() on SQLite, so use F() expressions there."
)


class Command(BaseCommand):
    help = (
        "DEVELOPMENT ONLY. Demonstrate a lost-update race condition with real "
        "threads on an isolated RaceDemoWallet row (never real user or "
        "financial data), and how F() expressions or row locks fix it."
    )

    def add_arguments(self, parser):
        parser.add_argument("--mode", choices=MODES, default="unsafe",
                            help="unsafe (shows the bug), atomic (F() fix) or lock (select_for_update).")
        parser.add_argument("--workers", type=int, default=5,
                            help=f"Concurrent threads (2-{MAX_WORKERS}, default 5).")
        parser.add_argument("--rounds", type=int, default=3,
                            help=f"Deposits per worker (1-{MAX_ROUNDS}, default 3).")
        parser.add_argument("--amount", type=int, default=100,
                            help=f"Deposit size in paisa (1-{MAX_AMOUNT}, default 100).")
        parser.add_argument("--barrier-timeout", type=float, default=10.0,
                            help="Seconds a worker waits at a barrier before giving up (default 10).")
        parser.add_argument("--join-timeout", type=float, default=60.0,
                            help="Maximum seconds to wait for all workers (default 60).")
        parser.add_argument("--keep", action="store_true",
                            help="Keep the demo wallet row afterwards for inspection.")

    def handle(self, *args, **options):
        ensure_development_environment("race_demo")

        for name, low, high in (
            ("workers", 2, MAX_WORKERS),
            ("rounds", 1, MAX_ROUNDS),
            ("amount", 1, MAX_AMOUNT),
        ):
            if not low <= options[name] <= high:
                raise CommandError(f"--{name} must be between {low} and {high}.")
        for name in ("barrier_timeout", "join_timeout"):
            if not 0.5 <= options[name] <= 600:
                raise CommandError(f"--{name.replace('_', '-')} must be between 0.5 and 600 seconds.")

        mode = options["mode"]
        self.stdout.write(self.style.MIGRATE_HEADING(f"Race condition demo: mode={mode}"))
        self.stdout.write(f"  {EXPLANATIONS[mode]}")

        try:
            result = run_race(
                mode,
                workers=options["workers"],
                rounds=options["rounds"],
                amount=options["amount"],
                barrier_timeout=options["barrier_timeout"],
                join_timeout=options["join_timeout"],
                keep=options["keep"],
            )
        except RowLockingUnsupported as exc:
            self.stdout.write(self.style.WARNING(f"SKIPPED: {exc}"))
            self.stdout.write(SQLITE_NOTE)
            self.stdout.write("Run the 'lock' mode against PostgreSQL to see real row locks.")
            return

        self.stdout.write("")
        self.stdout.write(f"  Database:       {result.vendor}")
        self.stdout.write(f"  Workers/rounds: {result.workers} x {result.rounds} deposits of {result.amount}")
        self.stdout.write(f"  Expected:       {result.expected}")
        self.stdout.write(f"  Final balance:  {result.final}")
        self.stdout.write(f"  Lost deposits:  {result.lost_deposits}")
        self.stdout.write(f"  Lock retries:   {result.lock_retries}")
        self.stdout.write(f"  Duration:       {result.duration:.2f}s")
        if result.kept:
            self.stdout.write(f"  Kept wallet run_id: {result.run_id}")
        else:
            self.stdout.write("  Demo wallet deleted.")
        if result.vendor == "sqlite":
            self.stdout.write("")
            self.stdout.write(SQLITE_NOTE)

        for error in result.errors:
            self.stderr.write(self.style.ERROR(f"  {error}"))
        if result.timed_out:
            raise CommandError("Workers did not finish within --join-timeout; demo aborted.")
        if result.errors:
            raise CommandError(f"{len(result.errors)} worker(s) failed; see errors above.")

        if result.lost_deposits:
            self.stdout.write(self.style.WARNING(
                f"Race condition reproduced: {result.lost_deposits} deposit(s) lost. "
                "Now try --mode atomic."
            ))
        else:
            self.stdout.write(self.style.SUCCESS("No deposits lost: the balance is correct."))
