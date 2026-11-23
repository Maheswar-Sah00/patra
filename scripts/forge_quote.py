"""Upload scanned Odia government PDFs and get a Forge preprocessing quote (no extraction launched)."""
import sys, time, json
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
paths = sys.argv[1:]
for p in paths:
    r = c.datasets.upload_file(p, name="forge-quote-" + p.split("/")[-1][:40])
    ds = r.dataset_id
    for i in range(40):
        q = c.datasets.get_preprocessing_credits(ds)
        d = q.model_dump() if hasattr(q, "model_dump") else q
        if d.get("is_final") or d.get("isFinal"):
            break
        time.sleep(5)
    print(p, ds, json.dumps(d, default=str)[:600], flush=True)
