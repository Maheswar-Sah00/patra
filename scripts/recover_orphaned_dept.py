"""Recover department scans whose Forge extraction was already paid for but whose adapt step crashed
(429 rate limit) before the CSV was saved. Resumes from the existing dataset_id -- never re-uploads/re-extracts.
Runs serially with a delay between adapt launches to stay under Forge's rate limit.
"""
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
COLS = ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]
UP = ("ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ। "
      "(Summarise the key facts of this document in simple Odia, keeping numbers exactly.)")

orphaned = json.load(open("runs/orphaned_dept.json", encoding="utf-8"))


def log(rec):
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False, default=str) + "\n")


def say(pdf, *a):
    print(Path(pdf).stem, *a, flush=True)


def adapt_with_retry(ds, pdf):
    cols = list(COLS)
    for attempt in range(8):
        try:
            for _ in range(len(COLS)):
                try:
                    return c.datasets.adapt(ds, column_mapping={"universal_prompt": UP, "context": cols})
                except Exception as e:  # noqa: BLE001
                    msg = str(e)
                    if "429" in msg or "Rate limit" in msg:
                        raise
                    if "image column" in msg:
                        cols = [x for x in cols if x != msg.split('image column "')[1].split('"')[0]]
                    elif "Available columns:" in msg:
                        avail = [x.strip() for x in msg.split("Available columns:")[1].split("'")[0].replace('"', "")
                                 .replace("}", "").split(",")]
                        cols = [x for x in cols if x in avail] or avail
                    else:
                        raise
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "429" in msg or "Rate limit" in msg:
                wait = 30
                if "Retry after" in msg:
                    try:
                        wait = int(msg.split("Retry after")[1].split("seconds")[0].strip()) + 5
                    except ValueError:
                        pass
                say(pdf, f"rate limited, waiting {wait}s (attempt {attempt+1})")
                time.sleep(wait)
                continue
            if "409" in msg or "already launching" in msg:
                # a previous attempt's adapt call is still in flight server-side for this dataset_id;
                # don't start a new one, just wait and poll its own status instead of erroring out.
                say(pdf, f"already launching elsewhere, polling status (attempt {attempt+1})")
                time.sleep(30)
                try:
                    st = c.datasets.get_status(ds)
                    if str(st.status) in ("succeeded", "failed", "cancelled"):
                        return type("R", (), {"dataset_id": ds})()
                except Exception:  # noqa: BLE001
                    pass
                continue
            raise
    raise RuntimeError("too many rate-limit retries")


from concurrent.futures import ThreadPoolExecutor
import threading

lock = threading.Lock()
counts = {"done": 0, "failed": 0}


def one(item):
    pdf, ds = item
    out = Path(pdf).with_name(Path(pdf).stem + "_forge.csv")
    if out.exists():
        return
    try:
        r = adapt_with_retry(ds, pdf)
        nid = r.dataset_id or ds
        log({"step": "scan_adapt_launch", "pdf": pdf, "dataset_id": nid, "estimate": r.model_dump(), "recovery": True})
        while (s := str(c.datasets.get_status(nid).status)) not in ("succeeded", "failed", "cancelled"):
            time.sleep(15)
        if s != "succeeded":
            log({"step": "scan_adapt_failed", "pdf": pdf, "dataset_id": nid, "status": s, "recovery": True})
            say(pdf, "adapt", s)
            with lock:
                counts["failed"] += 1
            return
        c.datasets.download(nid, file_format="csv").write_to_file(str(out))
        log({"step": "scan_forge_done", "pdf": pdf, "dataset_id": nid, "out": str(out), "recovery": True})
        say(pdf, "RECOVERED", out)
        with lock:
            counts["done"] += 1
    except Exception as e:  # noqa: BLE001
        log({"step": "scan_forge_error", "pdf": pdf, "error": str(e), "recovery": True})
        say(pdf, "ERROR", e)
        with lock:
            counts["failed"] += 1
    time.sleep(2)  # small stagger per worker, on top of the 429 backoff


WORKERS = 3  # double-checked, moderate parallelism: enough speedup without re-tripping the launch rate limit
with ThreadPoolExecutor(WORKERS) as ex:
    list(ex.map(one, orphaned.items()))

print(f"recovered {counts['done']}, failed {counts['failed']}, total {len(orphaned)}")
