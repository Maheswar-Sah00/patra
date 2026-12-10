"""Translate the audited SFT set into the remaining supported languages (beyond hi+te already done)."""
import json, sys, time
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
SRC = "f03a2356-63e0-4692-9d02-e91481673023"  # sft_adapted raw upload
LANGS = ["bn", "as", "ks", "sd", "ne", "sa", "mai", "kok"]
r = c.datasets.translate(SRC, sample_rate=1.0, languages=LANGS)
print("launch", r, flush=True)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "translate_rest", "src": SRC, "langs": LANGS, "resp": r.model_dump(), "ts": datetime.now().isoformat()}, default=str) + "\n")
ds = r.dataset_id
last = None
while True:
    st = c.datasets.get_status(ds)
    s = str(st.status)
    p = getattr(st.progress, "percent", None) if st.progress else None
    if (s, p) != last:
        print(time.strftime("%H:%M"), s, p, flush=True); last = (s, p)
    if s in ("succeeded", "failed", "cancelled"):
        break
    time.sleep(20)
if s == "succeeded":
    c.datasets.download(ds, file_format="csv").write_to_file("data/train/sft_rest_langs.csv")
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"step": "translate_rest_done", "out": "data/train/sft_rest_langs.csv", "ts": datetime.now().isoformat()}) + "\n")
    print("saved data/train/sft_rest_langs.csv")
else:
    print("translate_rest ended with status", s)
