"""Relaunch the v8 translate job with connection-error-tolerant polling.
Source dataset (sft_v8_enhanced.csv, already uploaded) = 10f94c0b-a0dd-4910-a198-a51b4b461f29
Previous attempt (a57ca88e...) failed server-side: 'job stalled more than allowable limit'.
"""
import json
import time
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
SRC = "10f94c0b-a0dd-4910-a198-a51b4b461f29"
LANGS = ["hi", "te", "bn", "as", "ks", "sd", "ne", "sa", "mai", "kok"]


def log(rec):
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, default=str) + "\n")


def get_status_retry(ds):
    for attempt in range(20):
        try:
            return c.datasets.get_status(ds)
        except Exception as e:  # noqa: BLE001
            print(f"poll error (attempt {attempt+1}): {e}", flush=True)
            time.sleep(20)
    raise RuntimeError("too many poll failures")


r = c.datasets.translate(SRC, sample_rate=1.0, languages=LANGS)
print("LAUNCH", r, flush=True)
log({"step": "translate_v8_retry", "src": SRC, "langs": LANGS, "resp": r.model_dump()})
ds = r.dataset_id
last = None
stalled_since = None
while True:
    st = get_status_retry(ds)
    s = str(st.status)
    p = getattr(st.progress, "percent", None) if st.progress else None
    if (s, p) != last:
        print(time.strftime("%H:%M"), s, p, flush=True)
        last = (s, p)
        stalled_since = None
    if s in ("succeeded", "failed", "cancelled"):
        break
    time.sleep(20)

if s == "succeeded":
    for attempt in range(10):
        try:
            c.datasets.download(ds, file_format="csv").write_to_file("data/train/sft_v8_translated.csv")
            break
        except Exception as e:  # noqa: BLE001
            print(f"download error (attempt {attempt+1}): {e}", flush=True)
            time.sleep(20)
    log({"step": "translate_v8_done", "dataset_id": ds, "out": "data/train/sft_v8_translated.csv"})
    print("saved data/train/sft_v8_translated.csv")
else:
    log({"step": "translate_v8_retry_failed", "dataset_id": ds, "status": s, "error": str(getattr(st, "error_data", None))})
    print("ended with status", s, getattr(st, "error_data", None))
