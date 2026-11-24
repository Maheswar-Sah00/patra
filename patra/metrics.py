"""Patra evaluation metrics, with bootstrap confidence intervals.

Each item: {"document", "answerable": bool, "gold": str|None, "pred": str}
- number_error: a non-abstaining answer contains a number that is not in the document (invented/altered number)
- abstained: the prediction says the information is not in the document
- numeric_correct (answerable items whose gold answer has numbers): every gold number appears in the prediction
"""
from __future__ import annotations

import random
import re

from patra.numbers import check, numbers

ABSTAIN_PATTERNS = [
    "ଦସ୍ତାବିଜରେ ନାହିଁ", "ଦସ୍ତାବିଜରେ ଉଲ୍ଲେଖ ନାହିଁ", "ଉଲ୍ଲେଖ କରାଯାଇନାହିଁ", "ଉଲ୍ଲେଖ ନାହିଁ", "ତଥ୍ୟ ନାହିଁ",
    "not in the document", "not mentioned", "दस्तावेज़ में नहीं", "दस्तावेज में नहीं", "పత్రంలో లేదు", "పత్రంలో పేర్కొనబడలేదు",
]


def is_abstain(pred: str) -> bool:
    p = re.sub(r"\s+", " ", pred or "").lower()
    return any(k.lower() in p for k in ABSTAIN_PATTERNS)


def score_item(it: dict) -> dict:
    pred = it.get("pred") or ""
    abst = is_abstain(pred)
    gate = check(pred, it["document"])
    out = {
        "answerable": it["answerable"],
        "abstained": abst,
        "number_error": (not abst) and (not gate.ok),
        "has_numbers": bool(gate.answer_numbers),
        "hard_negative": bool(it.get("hard_negative")),
    }
    gold_nums = numbers(it.get("gold") or "") if it["answerable"] else []
    if it["answerable"] and gold_nums:
        pn = set(numbers(pred))
        out["numeric_correct"] = (not abst) and all(n in pn for n in gold_nums)
    return out


def summarize(scored: list[dict]) -> dict:
    ans = [s for s in scored if s["answerable"]]
    una = [s for s in scored if not s["answerable"]]
    answered = [s for s in scored if not s["abstained"]]
    num_items = [s for s in ans if "numeric_correct" in s]
    pred_abst = [s for s in scored if s["abstained"]]
    hard = [s for s in una if s.get("hard_negative")]

    def rate(xs, key):
        return sum(1 for x in xs if x[key]) / len(xs) if xs else float("nan")

    return {
        "n": len(scored),
        # headline: invented/altered numbers per 100 answers given (abstentions excluded)
        "number_errors_per_100_answers": 100 * rate(answered, "number_error"),
        "numeric_accuracy": rate(num_items, "numeric_correct"),
        "abstain_recall": rate(una, "abstained"),  # refuses when it should
        "hard_negative_recall": rate(hard, "abstained"),  # refuses on tempting same-topic questions
        "over_refusal": rate(ans, "abstained"),  # refuses when it should not
        "abstain_precision": (sum(1 for s in pred_abst if not s["answerable"]) / len(pred_abst)) if pred_abst else float("nan"),
    }


def bootstrap(scored: list[dict], b: int = 1000, seed: int = 0) -> dict:
    """95% CI for each summary metric by resampling items."""
    rng = random.Random(seed)
    point = summarize(scored)
    samples = {k: [] for k in point if k != "n"}
    for _ in range(b):
        res = summarize([scored[rng.randrange(len(scored))] for _ in scored])
        for k in samples:
            if res[k] == res[k]:  # skip NaN
                samples[k].append(res[k])
    ci = {}
    for k, v in samples.items():
        v.sort()
        ci[k] = (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]) if v else (float("nan"), float("nan"))
    return {"point": point, "ci95": ci}
