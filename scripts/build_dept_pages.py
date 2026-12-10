"""Turn Forge-read department scans into a page pool for gen_qa.py / gen_hardneg.py (--source dept_train).

Usage: python scripts/build_dept_pages.py runs/forge_dept_train_quote.log data/raw/dept_odia_pages_train.json
The quote log maps each PDF to its Forge dataset id; the rows come from data/raw/forge_dept_<id8>.csv.
Pages with little Odia text are dropped. Any document whose prid is already in the held-out test pool
(data/raw/dept_odia_pages.json) is refused, so no test notice can reach training.
"""
import csv
import json
import re
import sys
from pathlib import Path

csv.field_size_limit(10**9)
ODIA = re.compile(r"[଀-୿]")
LETTER = re.compile(r"[A-Za-z଀-୿]")

log, out = sys.argv[1], sys.argv[2]
test_prids = {p["prid"] for p in json.load(open("data/raw/dept_odia_pages.json", encoding="utf-8"))}
index = {}
for f in ("data/raw/dept/index.jsonl",):
    for l in open(f, encoding="utf-8"):
        r = json.loads(l)
        index[r["file"]] = r

pool, stats = [], []
for line in open(log, encoding="utf-8"):
    parts = line.split()
    if len(parts) < 2 or not parts[0].endswith(".pdf"):
        continue
    path, ds = parts[0], parts[1]
    dept = path.split("/")[-2]
    prid = f"dept-{dept}-{Path(path).stem.lower()}"
    if prid in test_prids:
        sys.exit(f"refusing {path}: prid {prid} is in the held-out test pool")
    src = Path(f"data/raw/forge_dept_{ds[:8]}.csv")
    if not src.exists():
        print("missing", src)
        continue
    kept = 0
    for i, row in enumerate(csv.DictReader(src.open(encoding="utf-8"))):
        text = (row.get("original_context") or "").strip()
        letters = len(LETTER.findall(text))
        if letters < 200 or len(ODIA.findall(text)) / letters < 0.4:
            continue
        pool.append({"doc_id": f"{prid}-{i}", "prid": prid, "url": index.get(path, {}).get("url", ""),
                     "text": text[:2600]})
        kept += 1
    stats.append((path, kept))

json.dump(pool, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for s in stats:
    print(*s)
print(f"{len(pool)} Odia pages from {sum(1 for _, k in stats if k)} documents -> {out}")
