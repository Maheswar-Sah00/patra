"""Usage: python scripts/try_dpo_raw.py [pairs.csv] [model]
Raw-upload our preference pairs and try an alignment (SFT->DPO) run; cancel at once if the platform resolves it to plain SFT."""
import sys, time, json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(".env")
sys.path.insert(0, ".")
from adaption import Adaption
c = Adaption()
FILE = sys.argv[1] if len(sys.argv) > 1 else "data/train/dpo_pairs.csv"
MODEL = sys.argv[2] if len(sys.argv) > 2 else "Qwen/Qwen3.5-4B"
up = c.datasets.upload_file(FILE, name=f"patra-dpo-{MODEL[-2:]}-{datetime.now():%m%d-%H%M}",
                            processing_mode="raw", column_mapping={"prompt": "prompt", "chosen": "chosen", "rejected": "rejected"})
ds = up.dataset_id
while str(c.datasets.get_status(ds).status) in ("pending", "running"):
    time.sleep(10)
st = c.datasets.get_status(ds)
print("upload:", st, flush=True)
run = c.autoscientist.create(dataset_id=ds, model=MODEL, training_method="alignment", max_iterations=2, target_win_rate=0.95,
                             augmentation_domain_rows=0, augmentation_general_rows=0)
d = run.model_dump()
print("run:", json.dumps(d, default=str), flush=True)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "dpo_raw_try", "dataset_id": ds, "run": d, "ts": datetime.now().isoformat()}, default=str) + "\n")
if d.get("training_method") != "alignment":
    print("RESOLVED TO", d.get("training_method"), "-> cancelling", flush=True)
    print(c.autoscientist.cancel(run.id))
