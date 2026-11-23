"""Build the test-set annotation sheet for two native Odia readers.

Selects ~300 candidates from the Sep-Nov 2026 pool (75% answerable, mostly numeric; 25% "not in document"),
at most 3 questions per release, and writes one CSV per annotator (same rows, so we can compute Cohen's kappa).

Usage: python scripts/make_annotation_sheet.py cmo=120:data/qa/test_cand_cmo.jsonl pib=180:data/qa/test_cand_deepseek.jsonl,data/qa/test_cand_gemma.jsonl
"""
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, ".")
from patra.numbers import ABSTAIN_OR, numbers  # noqa: E402

N_TOTAL, ABSTAIN_SHARE, PER_RELEASE = 300, 0.25, 3
rng = random.Random(42)

def select(files, n_total):
    rows = []
    for f in files:
        rows += [json.loads(l) for l in open(f, encoding="utf-8")]
    seen_q, uniq = set(), []
    for r in rows:
        key = (r["doc_id"], r["question"].strip())
        if key not in seen_q:
            seen_q.add(key)
            uniq.append(r)
    ans = [r for r in uniq if r["answerable"]]
    abst = [r for r in uniq if not r["answerable"]]
    if any(r.get("hard_negative") for r in abst):  # prefer same-topic hard negatives over cross-document swaps
        abst = [r for r in abst if r.get("hard_negative")]
        rng.shuffle(abst)
    ans.sort(key=lambda r: (0 if numbers(r["answer"]) else 1, rng.random()))  # numeric first
    n_abst = int(n_total * ABSTAIN_SHARE)
    per_rel = defaultdict(int)
    out = []
    for pool, quota in ((ans, n_total - n_abst), (abst, n_abst)):
        got = 0
        for r in pool:
            if got >= quota:
                break
            if per_rel[r["prid"]] >= PER_RELEASE:
                continue
            per_rel[r["prid"]] += 1
            out.append(r)
            got += 1
    return out, len(uniq), len(per_rel)


picked, notes = [], []
for spec in sys.argv[1:]:
    name, rest = spec.split("=", 1)
    n, files = rest.split(":", 1)
    got, nu, nr = select(files.split(","), int(n))
    for r in got:
        r["source"] = name
    picked += got
    notes.append(f"{name}: {len(got)} picked from {nu} candidates over {nr} releases")
rng.shuffle(picked)

out_dir = Path("data/annotation")
out_dir.mkdir(parents=True, exist_ok=True)
json.dump(picked, open(out_dir / "test_candidates_300.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
header = ["id", "source", "date", "source_url", "document_ଦସ୍ତାବିଜ", "question_ପ୍ରଶ୍ନ", "draft_answer_ଉତ୍ତର",
          "Q1_question_is_natural_Odia (Y/N)", "Q2_answer_is_in_document (Y/N)",
          "Q3_draft_answer_is_fully_correct (Y/N/NA)", "Q4_correct_answer_if_draft_wrong", "notes"]
for who in ("annotator_A", "annotator_B"):
    with open(out_dir / f"patra_test_{who}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, r in enumerate(picked):
            draft = r["answer"] if r["answerable"] else ABSTAIN_OR
            w.writerow([f"T{i:03d}", r["source"], r["date"], r["url"], r["text"], r["question"], draft, "", "", "", "", ""])
print(f"picked {len(picked)} ({sum(1 for r in picked if not r['answerable'])} not-in-document) -> {out_dir}")
print("; ".join(notes))
