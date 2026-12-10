"""Merge newly Forge-read CMO press releases into data/raw/cmo_pages.json (same shape as the existing 83-doc pool).
Run after forge_batch.py has produced <file>_forge.csv for each new CMO PDF.
"""
import csv
import json
from pathlib import Path

csv.field_size_limit(10**9)
idx = {r["file"].replace("\\", "/"): r for r in map(json.loads, open("data/raw/cmo/index.jsonl", encoding="utf-8"))}
pages = json.load(open("data/raw/cmo_pages.json", encoding="utf-8"))
covered_urls = {p["url"] for p in pages}

added = 0
for csv_path in Path("data/raw/cmo").glob("*_forge.csv"):
    file_key = f"data/raw/cmo/{csv_path.stem[: -len('_forge')]}.pdf"
    meta = idx.get(file_key)
    if not meta or meta["url"] in covered_urls:
        continue
    for i, row in enumerate(csv.DictReader(csv_path.open(encoding="utf-8"))):
        text = (row.get("text") or row.get("original_context") or "").strip()
        if len(text) < 100:
            continue
        pages.append({"file": file_key.replace("/", "\\"), "page": i, "date": meta["date"], "url": meta["url"],
                      "title": meta["title"], "text": text})
        added += 1
    covered_urls.add(meta["url"])

json.dump(pages, open("data/raw/cmo_pages.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"added {added} pages, pool now {len(pages)} total")
