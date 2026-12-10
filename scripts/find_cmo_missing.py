import json
idx = [json.loads(l) for l in open("data/raw/cmo/index.jsonl", encoding="utf-8")]
pages = json.load(open("data/raw/cmo_pages.json", encoding="utf-8"))
covered_urls = {p["url"] for p in pages}
missing = [r for r in idx if r["url"] not in covered_urls]
print(len(idx), "indexed total,", len(covered_urls), "already have pages,", len(missing), "truly new")
for m in missing[:10]:
    print(m["file"], m["date"])
with open("runs/cmo_missing.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(m["file"] for m in missing))
