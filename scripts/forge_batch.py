"""One synthetic-scan batch through Forge, end to end: upload -> quote -> extract (per page) -> adapt -> download.

Usage: python scripts/forge_batch.py data/scans/b1.pdf [data/scans/b2.pdf ...]
Writes data/scans/<name>_forge.csv next to each PDF and logs every credit spend to runs/ledger.jsonl.
Refuses a batch whose quote exceeds the available balance. Batches run in parallel threads (network only).
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()


def _retrying(fn):
    def w(*a, **k):
        for i in range(60):
            try:
                return fn(*a, **k)
            except Exception as e:  # noqa: BLE001 - wait out launch-rate limits and dropped connections
                m = str(e)
                if "429" in m or "Rate limit" in m:
                    t = 30
                    if "Retry after" in m:
                        try:
                            t = int(m.split("Retry after")[1].split("seconds")[0].strip()) + 5
                        except ValueError:
                            pass
                elif "Connection" in m or "timed out" in m.lower() or any(x in m for x in ("502", "503", "504")):
                    t = min(20 * (i + 1), 300)
                else:
                    raise
                print("retry", fn.__name__, m[:60], "wait", t, flush=True)
                time.sleep(t)
        raise RuntimeError("too many retries")
    return w


for _n in ("upload_file", "get_preprocessing_credits", "launch_preprocessing", "get_status", "adapt", "download"):
    setattr(c.datasets, _n, _retrying(getattr(c.datasets, _n)))
COLS = ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]
UP = ("ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ। "
      "(Summarise the key facts of this document in simple Odia, keeping numbers exactly.)")


def log(rec):
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False, default=str) + "\n")


def say(pdf, *a):
    print(Path(pdf).stem, *a, flush=True)


def run(pdf):
    try:
        run1(pdf)
    except Exception as e:  # noqa: BLE001 - one file's failure must not kill the rest of the batch
        log({"step": "scan_forge_error", "pdf": pdf, "error": str(e)})
        say(pdf, "ERROR", e)


def run1(pdf):
    out = Path(pdf).with_name(Path(pdf).stem + "_forge.csv")
    if out.exists():
        return say(pdf, "already done", out)
    ds = c.datasets.upload_file(pdf, name="patra-scan-" + Path(pdf).stem).dataset_id
    for _ in range(60):
        q = c.datasets.get_preprocessing_credits(ds).model_dump()
        if q.get("is_final"):
            break
        time.sleep(5)
    say(pdf, "quote", q.get("extraction_cost"), "available", q.get("available_credits"))
    if q.get("insufficient_credits") or (q.get("extraction_cost") or 0) > (q.get("available_credits") or 0):
        log({"step": "scan_forge_refused", "pdf": pdf, "dataset_id": ds, "quote": q})
        return say(pdf, "REFUSED: not enough credits")
    log({"step": "scan_forge_launch", "pdf": pdf, "dataset_id": ds, "quote": q})
    c.datasets.launch_preprocessing(ds, preprocessing_mode="per_page")
    time.sleep(20)
    while str(c.datasets.get_status(ds).status) == "pending":
        time.sleep(15)
    cols = list(COLS)
    for _ in range(len(COLS)):
        try:
            r = c.datasets.adapt(ds, column_mapping={"universal_prompt": UP, "context": cols})
            break
        except Exception as e:  # noqa: BLE001 - drop columns Forge did not produce, as forge_view.py does
            msg = str(e)
            if "image column" in msg:
                cols = [x for x in cols if x != msg.split('image column "')[1].split('"')[0]]
            elif "Available columns:" in msg:
                avail = [x.strip() for x in msg.split("Available columns:")[1].split("'")[0].replace('"', "")
                         .replace("}", "").split(",")]
                cols = [x for x in cols if x in avail] or avail
            else:
                raise
    nid = r.dataset_id or ds
    log({"step": "scan_adapt_launch", "pdf": pdf, "dataset_id": nid, "estimate": r.model_dump()})
    while (s := str(c.datasets.get_status(nid).status)) not in ("succeeded", "failed", "cancelled"):
        time.sleep(20)
    if s != "succeeded":
        log({"step": "scan_adapt_failed", "pdf": pdf, "dataset_id": nid, "status": s})
        return say(pdf, "adapt", s)
    c.datasets.download(nid, file_format="csv").write_to_file(str(out))
    log({"step": "scan_forge_done", "pdf": pdf, "dataset_id": nid, "out": str(out)})
    say(pdf, "saved", out)


with ThreadPoolExecutor(int(__import__("os").environ.get("WORKERS", "12"))) as ex:
    list(ex.map(run, sys.argv[1:]))
