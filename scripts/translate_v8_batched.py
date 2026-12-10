"""Translate sft_v8_enhanced.csv into all 10 languages in small language-group batches,
to stay under Adaption's 180-minute per-job expansion-pipeline timeout (hit twice running
all 10 languages at once -- 4,670 credits spent for zero output across those two attempts).
Each batch is launched, polled to completion, and downloaded before the next one starts.
"""
import json
import time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
SRC = "10f94c0b-a0dd-4910-a198-a51b4b461f29"
LANGS = ["hi", "te", "bn", "as", "ks", "sd", "ne", "sa", "mai", "kok"]
BATCH = 2
OUT_DIR = Path("data/train/sft_v8_translated_batches")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def log(rec):
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, default=str) + "\n")


def get_status_retry(ds):
    for attempt in range(30):
        try:
            return c.datasets.get_status(ds)
        except Exception as e:  # noqa: BLE001
            print(f"poll error (attempt {attempt+1}): {e}", flush=True)
            time.sleep(20)
    raise RuntimeError("too many poll failures")


groups = [LANGS[i:i + BATCH] for i in range(0, len(LANGS), BATCH)]
for gi, langs in enumerate(groups):
    out = OUT_DIR / f"batch{gi}_{'_'.join(langs)}.csv"
    if out.exists():
        print(f"batch {gi} {langs} already done -> {out}", flush=True)
        continue
    print(f"=== batch {gi}: {langs} ===", flush=True)
    r = c.datasets.translate(SRC, sample_rate=1.0, languages=langs)
    log({"step": "translate_v8_batch", "batch": gi, "langs": langs, "resp": r.model_dump()})
    ds = r.dataset_id
    print("launched", ds, r.model_dump(), flush=True)
    last = None
    while True:
        st = get_status_retry(ds)
        s = str(st.status)
        p = getattr(st.progress, "percent", None) if st.progress else None
        if (s, p) != last:
            print(time.strftime("%H:%M"), gi, langs, s, p, flush=True)
            last = (s, p)
        if s in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(20)
    if s != "succeeded":
        log({"step": "translate_v8_batch_failed", "batch": gi, "langs": langs, "status": s,
             "error": str(getattr(st, "error_data", None))})
        print(f"batch {gi} {langs} FAILED: {s} {getattr(st, 'error_data', None)}", flush=True)
        continue
    for attempt in range(10):
        try:
            c.datasets.download(ds, file_format="csv").write_to_file(str(out))
            break
        except Exception as e:  # noqa: BLE001
            print(f"download error (attempt {attempt+1}): {e}", flush=True)
            time.sleep(20)
    log({"step": "translate_v8_batch_done", "batch": gi, "langs": langs, "out": str(out)})
    print(f"batch {gi} {langs} saved -> {out}", flush=True)

print("all batches attempted", flush=True)
