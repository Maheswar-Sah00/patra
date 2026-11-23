"""Raw-upload our preference pairs and try an alignment (SFT->DPO) run; cancel at once if the platform resolves it to plain SFT."""
import sys, time, json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(".env")
sys.path.insert(0, ".")
from adaption import Adaption
c = Adaption()
up = c.datasets.upload_file("data/train/dpo_pairs.csv", name=f"patra-dpo-pairs-{datetime.now():%m%d-%H%M}",
                            processing_mode="raw", column_mapping={"prompt": "prompt", "chosen": "chosen", "rejected": "rejected"})
ds = up.dataset_id
while str(c.datasets.get_status(ds).status) in ("pending", "running"):
    time.sleep(10)
st = c.datasets.get_status(ds)
print("upload:", st, flush=True)
run = c.autoscientist.create(dataset_id=ds, model="Qwen/Qwen3.5-4B", training_method="alignment", max_iterations=2,
                             augmentation_domain_rows=0, augmentation_general_rows=0)
d = run.model_dump()
print("run:", json.dumps(d, default=str), flush=True)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "dpo_raw_try", "dataset_id": ds, "run": d, "ts": datetime.now().isoformat()}, default=str) + "\n")
if d.get("training_method") != "alignment":
    print("RESOLVED TO", d.get("training_method"), "-> cancelling", flush=True)
    print(c.autoscientist.cancel(run.id))
