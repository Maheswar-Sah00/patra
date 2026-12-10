"""Upload sft_v8.csv (latest training mix, never yet trained) and launch AutoScientist on it."""
import json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()

up = c.datasets.upload_file("data/train/sft_v8.csv", name="patra-sft-v8")
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "raw_upload", "file": "data/train/sft_v8.csv", "dataset_id": up.dataset_id, "status": str(up.status), "ts": datetime.now().isoformat()}, default=str) + "\n")
print("uploaded", up.dataset_id, flush=True)

run = c.autoscientist.create(dataset_id=up.dataset_id, model="Qwen/Qwen3.5-4B", training_method="instruction",
                              max_iterations=3, target_win_rate=0.95)
with open("runs/ledger.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"step": "autoscientist_launch", "run": run.model_dump(), "ts": datetime.now().isoformat()}, default=str) + "\n")
print("launched", run, flush=True)
