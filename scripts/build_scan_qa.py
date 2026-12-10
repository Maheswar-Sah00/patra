"""Pair Forge-read synthetic scans with the existing (verified) QA of the same excerpts.

Usage: python scripts/build_scan_qa.py data/scans/b1 data/scans/b2 ...   (each <batch>.jsonl + <batch>_forge.csv)
Writes data/qa/train_scans.jsonl (answerable + swap negatives) and data/qa/hardneg_scans.jsonl, same format as
train_cmo.jsonl / hardneg_pib_train.jsonl, with "text" = what Forge read from the scan.

Code checks (a row is dropped if any fails):
  - the Forge row is matched to its page one-to-one by trigram containment (Forge rows carry no page number and
    come back unordered), containment >= 0.5;
  - answerable: every number in the answer is still in the scan text (patra.numbers.check), and >= 80% of the
    evidence quote's words survive OCR; otherwise OCR destroyed the answer and the row would teach guessing;
  - unanswerable rows keep their label: the clean excerpt lacked the answer, so its scan does too.
  - pages whose scan text is < 0.8 similar to the clean text are dropped: below that Forge starts inventing text
    (heavy calibration tier: Vietnamese, Latin/Tamil noise, fluent but invented Odia), which must not become context.
Reports character similarity (clean vs scan) per batch and per severity tier so the noise level is visible.
"""
import csv
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, ".")
from patra.numbers import check  # noqa: E402

csv.field_size_limit(10**9)
TAG = re.compile(r"<[^>]+>")


def norm(t):
    return re.sub(r"\s+", " ", TAG.sub(" ", t or "")).strip()


def grams(t):
    t = norm(t)
    return {t[i:i + 3] for i in range(len(t) - 2)}


def truthy(v):
    return v is True or str(v).lower() == "true"


qa = {}
for f in ["train_gemma", "train_deepseek", "train_cmo", "train_wcd", "hardneg_pib_train", "train_gemma_band", "train_gemma_band2", "train_gemma_band3", "train_gemma_band4", "train_gemma_band5"]:
    for l in (open(f"data/qa/{f}.jsonl", encoding="utf-8") if Path(f"data/qa/{f}.jsonl").exists() else []):
        r = json.loads(l)
        qa.setdefault(r["doc_id"], []).append(r)

MIN_SIM = 0.8
state, hard, sims, why = [], [], [], {"answer_lost": 0, "evidence_lost": 0, "unmatched_page": 0, "low_sim_page": 0}
tiers = {}
for b in sys.argv[1:]:
    meta = [json.loads(l) for l in open(f"{b}.jsonl", encoding="utf-8")]
    rows = [norm(r.get("original_context")) for r in csv.DictReader(open(f"{b}_forge.csv", encoding="utf-8"))]
    rg = [grams(r) for r in rows]
    bsims = []
    # Forge returns page rows in no fixed order: assign rows to pages one-to-one, best containment first
    # (share of the clean page's trigrams found in the row; Jaccard over-penalised noisy but faithful rows).
    mg = [grams(m["text"]) for m in meta]
    cand = sorted(((len(a & x) / max(1, len(a)), i, j) for i, a in enumerate(mg) for j, x in enumerate(rg)), reverse=True)
    assign, taken = {}, set()
    for sc, i, j in cand:
        if i not in assign and j not in taken:
            assign[i] = (sc, j)
            taken.add(j)
    for i, m in enumerate(meta):
        score, j = assign.get(i, (0, -1))
        tier = m["render"].get("tier", "light")
        t = tiers.setdefault(tier, {"pages": 0, "kept": 0, "sims": []})
        t["pages"] += 1
        if score < 0.5:
            why["unmatched_page"] += 1
            continue
        scan = rows[j]
        sim = SequenceMatcher(None, norm(m["text"]), scan, autojunk=False).ratio()
        bsims.append(sim)
        t["sims"].append(sim)
        if sim < MIN_SIM:
            why["low_sim_page"] += 1
            continue
        t["kept"] += 1
        for r in qa.get(m["doc_id"], []):
            row = {**r, "text": scan, "scan": {"batch": Path(b).name, "page": m["page"], "char_sim": round(sim, 3),
                                                "render": m["render"]}}
            if truthy(r.get("hard_negative")):
                hard.append(row)
            elif not truthy(r.get("answerable")):
                state.append(row)
            else:
                if not check(r["answer"], scan).ok:
                    why["answer_lost"] += 1
                    continue
                ev = (r.get("evidence") or "").split()
                if ev and sum(w in scan for w in ev) / len(ev) < 0.8:
                    why["evidence_lost"] += 1
                    continue
                state.append(row)
    sims += bsims
    print(f"{b}: {len(bsims)}/{len(meta)} pages matched, mean char similarity {sum(bsims) / max(1, len(bsims)):.3f}, "
          f"min {min(bsims, default=0):.3f}")

for path, rs in (("data/qa/train_scans.jsonl", state), ("data/qa/hardneg_scans.jsonl", hard)):
    with open(path, "w", encoding="utf-8") as f:
        for r in rs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
na = sum(1 for r in state if truthy(r.get("answerable")))
print(f"kept: {na} answerable, {len(state) - na} swap negatives, {len(hard)} hard negatives; dropped {why}")
for k, t in sorted(tiers.items()):
    print(f"tier {k}: {t['kept']}/{t['pages']} pages kept, mean similarity of matched {sum(t['sims']) / max(1, len(t['sims'])):.3f}")
print(f"overall mean char similarity {sum(sims) / max(1, len(sims)):.3f} over {len(sims)} pages")
