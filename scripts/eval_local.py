"""Evaluate Patra served locally by llama-server (OpenAI-compatible) on an eval set, to check the offline GGUF build
matches the Kaggle (HF + PEFT, fp16) numbers.
Usage: python scripts/eval_local.py data/test/test_candidates.jsonl runs/eval/local_v2_t.jsonl [n] [url]"""
import json
import sys
import time

import requests

sys.path.insert(0, ".")
from patra.fmt import build_prompt  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
# 127.0.0.1, not localhost: other local services (e.g. Docker) can also hold the port on ::1 / 0.0.0.0
url = sys.argv[4] if len(sys.argv) > 4 else "http://127.0.0.1:8091"
items = [json.loads(l) for l in open(src, encoding="utf-8")][:n]
# Resume: keep rows already written, continue after them
try:
    done = sum(1 for _ in open(out, encoding="utf-8"))
except FileNotFoundError:
    done = 0
t0 = time.time()
with open(out, "a", encoding="utf-8") as f:
    for i, it in enumerate(items):
        if i < done:
            continue
        prompt = it.get("prompt") or build_prompt(it["document"], it["question"])
        r = requests.post(f"{url}/v1/chat/completions", timeout=600, json={
            "messages": [{"role": "user", "content": prompt}], "max_tokens": 256, "temperature": 0})
        r.raise_for_status()
        pred = r.json()["choices"][0]["message"]["content"].split("</think>")[-1].strip()
        f.write(json.dumps({**it, "i": i, "id": it.get("id", i), "pred": pred, "model": "patra-4b-gguf-q4km"},
                           ensure_ascii=False) + "\n")
        f.flush()
        print(f"{i + 1}/{len(items)} {time.time() - t0:.0f}s", flush=True)
