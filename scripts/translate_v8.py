"""Upload sft_v8_enhanced.csv and translate into all 10 supported languages (hi, te, bn, as, ks, sd, ne, sa, mai, kok)."""
import json, sys, time
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
LANGS = ["hi", "te", "bn", "as", "ks", "sd", "ne", "sa", "mai", "kok"]

up = c.datasets.upload_file("data/train/sft_v8_enhanced.csv", name="patra-sft-v8-enhanced",
                             processing_mode="raw", column_mapping={"prompt": "prompt", "completion": "completion"})
print("uploaded", up.dataset_id, up.status, flush=True)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "raw_upload", "file": "data/train/sft_v8_enhanced.csv", "dataset_id": up.dataset_id}, default=str) + "\n")

for _ in range(60):
    st = c.datasets.get_status(up.dataset_id)
    if str(st.status) == "ready":
        break
    time.sleep(10)

r = c.datasets.translate(up.dataset_id, sample_rate=1.0, languages=LANGS, estimate=True)
print("ESTIMATE", r, flush=True)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "translate_v8_estimate", "src": up.dataset_id, "langs": LANGS, "resp": r.model_dump()}, default=str) + "\n")

if len(sys.argv) > 1 and sys.argv[1] == "--go":
    r = c.datasets.translate(up.dataset_id, sample_rate=1.0, languages=LANGS)
    print("LAUNCH", r, flush=True)
    with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"step": "translate_v8", "src": up.dataset_id, "langs": LANGS, "resp": r.model_dump()}, default=str) + "\n")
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
        c.datasets.download(ds, file_format="csv").write_to_file("data/train/sft_v8_translated.csv")
        with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"step": "translate_v8_done", "out": "data/train/sft_v8_translated.csv"}) + "\n")
        print("saved data/train/sft_v8_translated.csv")
    else:
        print("ended with status", s)
