"""Build the dept_train Q&A pool from the new per-file Forge outputs (data/raw/dept/<dept>/<file>_forge.csv),
produced by scripts/forge_batch.py. Replaces build_dept_pages.py's quote-log format for the backlog run.
Writes data/raw/dept_odia_pages_train.json: [{doc_id, prid, text}]
"""
import csv
import json
import re
from pathlib import Path

csv.field_size_limit(10**9)
ODIA = re.compile(r"[଀-୿]")
LETTER = re.compile(r"[A-Za-z଀-୿]")
test_prids = {p["prid"] for p in json.load(open("data/raw/dept_odia_pages.json", encoding="utf-8"))} if Path("data/raw/dept_odia_pages.json").exists() else set()

pool = []
n_files = 0
for csv_path in Path("data/raw/dept").rglob("*_forge.csv"):
    dept = csv_path.parent.name
    stem = csv_path.stem[: -len("_forge")]
    prid = f"dept-{dept}-{stem.lower()}"
    if prid in test_prids:
        continue
    n_files += 1
    for i, row in enumerate(csv.DictReader(csv_path.open(encoding="utf-8"))):
        text = (row.get("text") or row.get("original_context") or "").strip()
        letters = len(LETTER.findall(text))
        if letters < 200 or len(ODIA.findall(text)) / letters < 0.4:
            continue
        pool.append({"doc_id": f"{prid}-{i}", "prid": prid, "text": text[:2600]})

json.dump(pool, open("data/raw/dept_odia_pages_train.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{len(pool)} Odia pages from {n_files} forge csvs -> data/raw/dept_odia_pages_train.json")
