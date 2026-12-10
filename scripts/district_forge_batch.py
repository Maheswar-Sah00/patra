"""Forge-extract the district-collectorate PDFs queued in runs/district_full_batch.txt,
with 429 retry/backoff (shares the account-wide launch-rate quota with v9 recovery and
the translate batches, so this will be slow and interleaved with them -- that's expected).
"""
import json
import time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()


def log(rec):
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({**rec, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, default=str) + "\n")


def say(pdf, *a):
    print(Path(pdf).stem, *a, flush=True)


def with_retry(fn, pdf, label):
    for attempt in range(10):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "429" in msg or "Rate limit" in msg:
                wait = 30
                if "Retry after" in msg:
                    try:
                        wait = int(msg.split("Retry after")[1].split("seconds")[0].strip()) + 5
                    except ValueError:
                        pass
                say(pdf, f"{label} rate limited, waiting {wait}s (attempt {attempt+1})")
                time.sleep(wait)
                continue
            if "Connection" in msg or "connect" in msg.lower():
                say(pdf, f"{label} connection error, retrying in 15s (attempt {attempt+1})")
                time.sleep(15)
                continue
            raise
    raise RuntimeError(f"too many retries on {label} for {pdf}")


def poll(ds, pdf):
    while True:
        try:
            s = str(c.datasets.get_status(ds).status)
        except Exception as e:  # noqa: BLE001
            say(pdf, f"poll error, retrying: {e}")
            time.sleep(15)
            continue
        if s in ("succeeded", "failed", "cancelled"):
            return s
        time.sleep(10)


def run(pdf):
    out = Path(pdf).with_name(Path(pdf).stem + "_forge.csv")
    if out.exists():
        return say(pdf, "already done")
    try:
        ds = with_retry(lambda: c.datasets.upload_file(pdf, name="patra-district-" + Path(pdf).stem), pdf, "upload").dataset_id
        q = with_retry(lambda: c.datasets.launch_preprocessing(ds, preprocessing_mode="per_page"), pdf, "extract")
        log({"step": "scan_forge_launch", "pdf": pdf, "dataset_id": ds, "quote": q.model_dump(), "district": True})
        say(pdf, "quote", q.estimated_credits_consumed if hasattr(q, "estimated_credits_consumed") else "?")
        s = poll(ds, pdf)
        if s != "succeeded":
            log({"step": "scan_forge_failed", "pdf": pdf, "dataset_id": ds, "status": s, "district": True})
            return say(pdf, "extract", s)
        r = with_retry(lambda: c.datasets.adapt(ds, column_mapping={
            "universal_prompt": ("ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ।"),
            "context": ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]}), pdf, "adapt")
        nid = r.dataset_id or ds
        log({"step": "scan_adapt_launch", "pdf": pdf, "dataset_id": nid, "estimate": r.model_dump(), "district": True})
        s = poll(nid, pdf)
        if s != "succeeded":
            log({"step": "scan_adapt_failed", "pdf": pdf, "dataset_id": nid, "status": s, "district": True})
            return say(pdf, "adapt", s)
        c.datasets.download(nid, file_format="csv").write_to_file(str(out))
        log({"step": "scan_forge_done", "pdf": pdf, "dataset_id": nid, "out": str(out), "district": True})
        say(pdf, "saved", out)
    except Exception as e:  # noqa: BLE001
        log({"step": "scan_forge_error", "pdf": pdf, "error": str(e), "district": True})
        say(pdf, "ERROR", e)


pdfs = [l.strip() for l in open("runs/district_full_batch.txt", encoding="utf-8") if l.strip()]
print(f"processing {len(pdfs)} district files serially (shared rate limit)", flush=True)
for p in pdfs:
    run(p)
    time.sleep(2)
print("done")
