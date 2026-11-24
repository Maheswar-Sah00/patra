"""Run Patra eval kernels through Kaggle's 2-GPU-session limit: keep MAX running, push the next as one finishes,
download each finished kernel's predictions to runs/eval/.

Usage: python kaggle/queue_run.py <tag> <tag> ...   (tags already running are picked up, not re-pushed)
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import push  # noqa: E402

MAX = 2


def status(tag):
    try:
        out = push.sh("kaggle", "kernels", "status", f"{push.USER}/patra-eval-{tag.replace('_', '-')}")
    except subprocess.CalledProcessError:
        return "none"
    for s in ("RUNNING", "QUEUED", "COMPLETE", "ERROR", "CANCEL"):
        if s in out.upper():
            return s.lower()
    return "unknown"


pending = list(sys.argv[1:])
running = [t for t in pending if status(t) in ("running", "queued")]
pending = [t for t in pending if t not in running]
print("running", running, "pending", pending, flush=True)
while running or pending:
    for t in list(running):
        s = status(t)
        if s in ("complete", "error", "cancel"):
            print(f"DONE {t} {s}", flush=True)
            push.fetch([t])
            running.remove(t)
    while pending and len(running) < MAX:
        t = pending.pop(0)
        push.run([t], wait=False)
        time.sleep(20)
        s = status(t)
        if s in ("running", "queued"):
            running.append(t)
            print(f"STARTED {t}", flush=True)
        else:  # session limit still hit: retry later
            pending.insert(0, t)
            print(f"retry {t} ({s})", flush=True)
            break
    time.sleep(90)
print("ALL_DONE", flush=True)
