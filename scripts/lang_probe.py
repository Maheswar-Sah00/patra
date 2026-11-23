"""Probe which target languages Adaption Translate/Localize accept. Uses estimate=True only (no credits spent)."""
import json, sys, time
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption

c = Adaption()
ds_id = sys.argv[1] if len(sys.argv) > 1 else None
if not ds_id:
    r = c.datasets.upload_file("data/probe/probe.csv", name="lang-probe", processing_mode="raw",
                               column_mapping={"prompt": "prompt", "completion": "completion"})
    ds_id = getattr(r, "dataset_id", None) or getattr(r, "id", None)
    print("uploaded", ds_id, r)
    for _ in range(30):
        st = c.datasets.get_status(ds_id)
        s = getattr(st, "status", st)
        print("status", s)
        if str(s) in ("succeeded", "ready", "completed", "failed"):
            break
        time.sleep(5)

codes = ["hi", "or", "as", "bn", "ks", "sd", "ne", "sa", "mai", "sat", "brx", "kok", "gom", "doi", "mni", "bho", "sat-Olck"]
out = {}
for code in codes:
    try:
        e = c.datasets.translate(ds_id, sample_rate=1.0, languages=[code], estimate=True)
        out[code] = "OK " + str(getattr(e, "estimated_credits_consumed", e))[:120]
    except Exception as ex:
        out[code] = "ERR " + str(ex)[:300]
    print(code, out[code], flush=True)
json.dump(out, open("data/probe/lang_probe_result.json", "w"), indent=1)
