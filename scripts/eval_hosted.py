"""Score an Adaption-hosted model on a Patra eval file (same prompt the trained model sees).

Usage:
  python scripts/eval_hosted.py --model glm-5.2 --data data/train/sft_val.jsonl --out runs/eval/val_glm-5.2.jsonl
Prints the metrics with 95% bootstrap CIs; checkpoints every prediction so it can resume.
"""
import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, ".")
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

from patra.fmt import build_prompt  # noqa: E402
from patra.metrics import bootstrap, score_item  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=8000)
    a = ap.parse_args()

    items = [json.loads(l) for l in open(a.data, encoding="utf-8")]
    for i, it in enumerate(items):
        it.setdefault("id", i)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out.exists():
        for l in out.open(encoding="utf-8"):
            r = json.loads(l)
            if r.get("pred"):
                done[r["id"]] = r
    todo = [it for it in items if it["id"] not in done]
    print(f"{a.model}: {len(items)} items, {len(done)} done, {len(todo)} to run", flush=True)
    c = Adaption()
    lock = threading.Lock()

    def run(it):
        t0 = time.time()
        pred, err = None, None
        for attempt in range(3):
            try:
                r = c.responses.create(model=a.model, input=build_prompt(it["document"], it["question"]),
                                       temperature=0.0, max_output_tokens=a.max_tokens)
                pred = (r.output_text or "").strip()
                break
            except Exception as e:  # noqa: BLE001
                err = str(e)[:200]
                time.sleep(5 * (attempt + 1))
        rec = {**it, "model": a.model, "pred": pred, "error": err, "secs": round(time.time() - t0, 1)}
        with lock, out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    with ThreadPoolExecutor(a.workers) as ex:
        new = list(ex.map(run, todo))
    recs = list(done.values()) + new
    empty = sum(1 for r in recs if not r["pred"])  # empty output = failure, reported separately and excluded
    scored = [score_item(r) for r in recs if r["pred"]]
    res = bootstrap(scored)
    print(json.dumps({"model": a.model, "n": len(recs), "empty_preds": empty,
                      **{k: round(v, 4) for k, v in res["point"].items()},
                      "ci95": {k: [round(x, 4) for x in v] for k, v in res["ci95"].items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
