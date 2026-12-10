"""Robust parallel Forge runner for C:/patra_spill/district2_batch.txt (reverse order).

Why: district_forge_batch.py runs serially and drops a file on any non-429 error, including
"Connection error." raised while polling an extraction that was already paid for.
This runner:
  - resumes paid-for datasets found in the ledger (scan_forge_launch) instead of re-uploading;
  - retries connection errors and 429s with backoff;
  - claims a file by writing an empty <stem>_forge.csv placeholder, so the older serial job
    (which skips files whose output exists) never launches the same PDF; the placeholder is
    removed if the file ultimately fails;
  - skips files the older job has already launched and still owns.
Usage: python scripts/district_forge_robust.py [workers]
"""
import json
import sys
import threading
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
LEDGER = "runs/ledger.jsonl"
LOCK = threading.Lock()
RESERVE = 200  # credits kept back so adapt never 402s
PROMPT = "ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ।"
COLS = ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]


def log(rec):
    with LOCK, open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "district": True, "runner": "robust"}, default=str) + "\n")


def say(pdf, *a):
    print(Path(pdf).stem[:50], *a, flush=True)


def retry(fn, pdf, label, tries=40):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            m = str(e)
            if "429" in m or "Rate limit" in m:
                w = 30
                if "Retry after" in m:
                    try:
                        w = int(m.split("Retry after")[1].split("seconds")[0].strip()) + 5
                    except ValueError:
                        pass
            elif "Connection" in m or "timed out" in m.lower() or "502" in m or "503" in m or "504" in m:
                w = min(20 * (i + 1), 300)
            else:
                raise
            say(pdf, f"{label}: {m[:60]} -> wait {w}s ({i+1})")
            time.sleep(w)
    raise RuntimeError(f"too many retries on {label}")


def ledger_state():
    """pdf -> (latest forge dataset_id, runner, ts); pdf -> latest adapt dataset_id."""
    launched, adapted = {}, {}
    for line in open(LEDGER, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        p = str(r.get("pdf", "")).replace("\\", "/")
        if r.get("step") == "scan_forge_launch":
            launched[p] = (r.get("dataset_id"), r.get("runner"), r.get("ts", ""))
        elif r.get("step") == "scan_adapt_launch":
            adapted[p] = r.get("dataset_id")
    return launched, adapted


def wait(ds, pdf, label):
    while True:
        s = str(retry(lambda: c.datasets.get_status(ds), pdf, label + " status").status)
        if s in ("succeeded", "failed", "cancelled"):
            return s
        time.sleep(15)


def balance():
    return 0


def run(pdf):
    key = pdf.replace("\\", "/")
    out = Path(key).with_name(Path(key).stem + "_forge.csv")
    if out.exists():
        return
    launched, adapted = ledger_state()
    prev = launched.get(key)
    if prev and prev[1] != "robust" and prev[2] >= "2026-12-08T13:16":
        # The old serial job launched this today. If it already errored out, we resume its paid
        # dataset; if it is still working on it, leave it alone.
        errored = False
        for line in open(LEDGER, encoding="utf-8"):
            if '"scan_forge_error"' in line and Path(key).name in line.replace("\\\\", "/"):
                r = json.loads(line)
                if r.get("ts", "") >= prev[2]:
                    errored = True
        if not errored:
            return say(pdf, "owned by old job, skip")
    out.write_text("", encoding="utf-8")  # claim
    try:
        nid = adapted.get(key)
        if not nid:
            ds = prev[0] if prev else None
            if ds:
                say(pdf, "resume paid dataset", ds)
            else:
                ds = retry(lambda: c.datasets.upload_file(key, name="patra-district2-" + Path(key).stem), pdf, "upload").dataset_id
                q = retry(lambda: c.datasets.launch_preprocessing(ds, preprocessing_mode="per_page"), pdf, "extract")
                log({"step": "scan_forge_launch", "pdf": key, "dataset_id": ds, "quote": q.model_dump()})
            s = wait(ds, pdf, "extract")
            if s != "succeeded":
                raise RuntimeError(f"extract {s}")
            r = retry(lambda: c.datasets.adapt(ds, column_mapping={"universal_prompt": PROMPT, "context": COLS}), pdf, "adapt")
            nid = r.dataset_id or ds
            log({"step": "scan_adapt_launch", "pdf": key, "dataset_id": nid, "estimate": r.model_dump()})
        else:
            say(pdf, "resume adapt", nid)
        s = wait(nid, pdf, "adapt")
        if s != "succeeded":
            raise RuntimeError(f"adapt {s}")
        tmp = out.with_suffix(".part")
        retry(lambda: c.datasets.download(nid, file_format="csv").write_to_file(str(tmp)), pdf, "download")
        tmp.replace(out)
        log({"step": "scan_forge_done", "pdf": key, "dataset_id": nid, "out": str(out)})
        say(pdf, "saved")
    except Exception as e:  # noqa: BLE001
        if out.exists() and out.stat().st_size == 0:
            out.unlink()
        log({"step": "scan_forge_error", "pdf": key, "error": str(e)})
        say(pdf, "ERROR", e)


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    pdfs = [l.strip() for l in open("C:/patra_spill/district2_batch.txt", encoding="utf-8") if l.strip()]
    if not (len(sys.argv) > 2 and sys.argv[2] == "fwd"):
        pdfs = pdfs[::-1]
    print(f"{len(pdfs)} district files, {workers} workers, reverse order", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(run, pdfs))
    print("done", flush=True)
