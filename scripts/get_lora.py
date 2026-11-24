"""Download an AutoScientist run's best LoRA (a zstd tar despite the .tgz name) and extract it.

Usage: python scripts/get_lora.py <experiment_id> <name>   -> models/<name>/
"""
import io
import json
import sys
import tarfile
from pathlib import Path

import zstandard
from dotenv import load_dotenv

load_dotenv(".env")
from adaption import Adaption  # noqa: E402

exp, name = sys.argv[1], sys.argv[2]
c = Adaption()
r = c.autoscientist.get(exp)
assert r.status == "succeeded" and r.download_available, (r.status, r.download_available)
blob = Path(f"models/{name}.tgz")
c.autoscientist.download(exp).write_to_file(blob)
out = Path("models") / name
out.mkdir(parents=True, exist_ok=True)
raw = blob.read_bytes()
data = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)).read() if raw[:4] == b"\x28\xb5\x2f\xfd" else raw
mode = "r:gz" if data[:2] == b"\x1f\x8b" else "r:"
with tarfile.open(fileobj=io.BytesIO(data), mode=mode) as t:
    t.extractall(out, filter="data")
meta = {"experiment_id": exp, "model": r.model, "training_method": r.training_method, "best_win_rate": r.best_win_rate,
        "iterations_completed": r.iterations_completed, "dataset_id": r.dataset_id,
        "best_hyperparams": r.best_hyperparams.model_dump() if r.best_hyperparams else None}
(out / "patra_run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(name, "->", sorted(p.name for p in out.rglob("*") if p.is_file())[:12])
