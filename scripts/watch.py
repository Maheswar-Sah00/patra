"""Print one line whenever an AutoScientist run or dataset job changes state; exit when all reach a terminal state.
Usage: python scripts/watch.py as:<run_id> ds:<dataset_id> ...
"""
import sys
import time

from dotenv import load_dotenv

load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
targets = sys.argv[1:]
last = {}
TERMINAL = {"succeeded", "failed", "cancelled"}
while True:
    open_ = 0
    for t in targets:
        kind, _id = t.split(":", 1)
        try:
            if kind == "as":
                r = c.autoscientist.get(_id)
                state = f"{r.status} iters={r.iterations_completed}/{r.max_iterations} best_win={r.best_win_rate} err={r.error}"
                status = str(r.status)
            else:
                s = c.datasets.get_status(_id)
                p = getattr(s, "progress", None)
                pct = getattr(p, "percent", None) if p else None
                state = f"{s.status} {pct}%"
                status = str(s.status)
                if pct is not None:  # report progress in 10% steps only
                    state = f"{s.status} {int(pct) // 10 * 10}%"
        except Exception as e:  # noqa: BLE001
            state, status = f"poll_error {str(e)[:100]}", "?"
        if last.get(t) != state:
            print(f"{time.strftime('%H:%M')} {kind} {_id[:8]} {state}", flush=True)
            last[t] = state
        if status not in TERMINAL:
            open_ += 1
    if open_ == 0:
        print("ALL_TERMINAL", flush=True)
        break
    time.sleep(60)
