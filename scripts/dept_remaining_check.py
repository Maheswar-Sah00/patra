import json
launched = set()
for l in open("runs/ledger.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r.get("step") == "scan_forge_launch" and "dept/" in str(r.get("pdf", "")):
        launched.add(r["pdf"].replace("\\", "/"))
all_files = set(l.strip().replace("\\", "/") for l in open("runs/dept_backlog_rest.txt", encoding="utf-8") if l.strip())
never = all_files - launched
print("total remaining-list files:", len(all_files))
print("ever launched (extraction already paid):", len(launched))
print("never touched yet (no cost spent):", len(never))
with open("runs/dept_never_touched.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(never)))
