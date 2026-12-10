"""Recover district-collectorate scans whose Forge extraction was already paid for (550 credits
escrowed across 49 files) but whose adapt step crashed with a plain connection error overnight
before the CSV was saved (district_forge_batch.py had no retry for non-429 errors). Resumes from
the existing dataset_id -- never re-uploads/re-extracts, so no extra credits are spent.
"""
import json
import time
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
COLS = ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]
UP = ("ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ।")

orphaned = json.load(open("runs/orphaned_district.json", encoding="utf-8"))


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
                say(pdf, f"already launching elsewhere, polling status (attempt {attempt+1})")
                time.sleep(30)
                try:
                    st = c.datasets.get_status(ds)
                    if str(st.status) in ("succeeded", "failed", "cancelled"):
                        return type("R", (), {"dataset_id": ds})()
                except Exception:  # noqa: BLE001
                    pass
                continue
            if "Connection" in msg or "connect" in msg.lower():
                say(pdf, f"connection error, retrying (attempt {attempt+1})")
                time.sleep(15)
                continue
            raise
    raise RuntimeError("too many retries")


def get_status_retry(ds):
    for attempt in range(20):
        try:
            return c.datasets.get_status(ds)
        except Exception as e:  # noqa: BLE001
            say(ds, f"poll error, retrying (attempt {attempt+1}): {e}")
            time.sleep(15)
    raise RuntimeError("too many poll failures")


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
        # first check if the original Forge extraction itself actually succeeded server-side
        st = get_status_retry(ds)
        s = str(st.status)
        if s not in ("succeeded",):
            if s in ("failed", "cancelled"):
                log({"step": "scan_forge_failed", "pdf": pdf, "dataset_id": ds, "status": s, "district": True, "recovery": True})
                say(pdf, "extract", s)
                with lock:
                    counts["failed"] += 1
                return
            # still running -- wait it out
            while (s := str(get_status_retry(ds).status)) not in ("succeeded", "failed", "cancelled"):
                time.sleep(15)
            if s != "succeeded":
                log({"step": "scan_forge_failed", "pdf": pdf, "dataset_id": ds, "status": s, "district": True, "recovery": True})
                say(pdf, "extract", s)
                with lock:
                    counts["failed"] += 1
                return
        r = adapt_with_retry(ds, pdf)
        nid = r.dataset_id or ds
        log({"step": "scan_adapt_launch", "pdf": pdf, "dataset_id": nid, "estimate": r.model_dump() if hasattr(r, "model_dump") else str(r), "district": True, "recovery": True})
        while (s := str(get_status_retry(nid).status)) not in ("succeeded", "failed", "cancelled"):
            time.sleep(15)
        if s != "succeeded":
            log({"step": "scan_adapt_failed", "pdf": pdf, "dataset_id": nid, "status": s, "district": True, "recovery": True})
            say(pdf, "adapt", s)
            with lock:
                counts["failed"] += 1
            return
        c.datasets.download(nid, file_format="csv").write_to_file(str(out))
        log({"step": "scan_forge_done", "pdf": pdf, "dataset_id": nid, "out": str(out), "district": True, "recovery": True})
        say(pdf, "RECOVERED", out)
        with lock:
            counts["done"] += 1
    except Exception as e:  # noqa: BLE001
        log({"step": "scan_forge_error", "pdf": pdf, "error": str(e), "district": True, "recovery": True})
        say(pdf, "ERROR", e)
        with lock:
            counts["failed"] += 1
    time.sleep(2)


WORKERS = 3
with ThreadPoolExecutor(WORKERS) as ex:
    list(ex.map(one, orphaned.items()))

print(f"recovered {counts['done']}, failed {counts['failed']}, total {len(orphaned)}")
