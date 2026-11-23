"""Preference pairs for Patra's DPO stage. Every rejected answer is wrong in exactly one way the gate can verify.

Kinds of rejected answers:
  number_swap    - answerable: the correct answer with one number changed (value not in the document)
  false_refusal  - answerable: refuses although the document has the answer
  invented       - unanswerable: answers with a number that is not in the document (taken from another release)
  digit_script   - answerable: correct value but one number converted to a different value via a common slip (x10, ±1 digit)
"""
from __future__ import annotations

import random
import re

from patra.numbers import ABSTAIN_OR, numbers, to_ascii

_NUM_SPAN = re.compile(r"[0-9୦-୯]+(?:[,.][0-9୦-୯]+)*")
_TO_ODIA = str.maketrans("0123456789", "୦୧୨୩୪୫୬୭୮୯")


def _format_like(original: str, value: int) -> str:
    """Render value in the same script and comma style as the original span."""
    s = f"{value:,}" if "," in original else str(value)
    return s.translate(_TO_ODIA) if any("୦" <= ch <= "୯" for ch in original) else s


def perturb_number(answer: str, document: str, rng: random.Random) -> str | None:
    """Change one integer in the answer to a plausible value that does NOT appear in the document."""
    spans = [m for m in _NUM_SPAN.finditer(answer) if "." not in m.group(0)]
    if not spans:
        return None
    doc_nums = set(numbers(document))
    rng.shuffle(spans)
    for m in spans:
        raw = m.group(0)
        try:
            v = int(to_ascii(raw).replace(",", ""))
        except ValueError:
            continue
        if 1900 <= v <= 2100:  # leave years alone; changing them is too easy to spot
            continue
        cands = [v + 1, v - 1, v * 10, v // 10, v + 10 ** max(0, len(str(v)) - 2), v * 2]
        cands = [c for c in cands if c > 0 and c != v and str(c) not in doc_nums]
        if not cands:
            continue
        new = _format_like(raw, rng.choice(cands))
        return answer[: m.start()] + new + answer[m.end():]
    return None


def make_pairs(rows: list[dict], seed: int = 0, per_row: int = 3) -> list[dict]:
    """rows: dicts with document, question, answer (target text), answerable (bool), other_answer (optional, for invented)."""
    rng = random.Random(seed)
    numeric_answers = [r["answer"] for r in rows if r["answerable"] and numbers(r["answer"])]
    out = []
    for r in rows:
        doc, q, chosen = r["document"], r["question"], r["answer"]
        rejected = []
        if r["answerable"]:
            for _ in range(per_row - 1):
                p = perturb_number(chosen, doc, rng)
                if p and p not in [x for x, _ in rejected]:
                    rejected.append((p, "number_swap"))
            rejected.append((ABSTAIN_OR, "false_refusal"))
        else:
            doc_nums = set(numbers(doc))
            pool = [a for a in rng.sample(numeric_answers, min(40, len(numeric_answers)))
                    if not (set(numbers(a)) & doc_nums)]
            for a in pool[:per_row]:
                rejected.append((a, "invented"))
        for rej, kind in rejected[:per_row]:
            out.append({"document": doc, "question": q, "chosen": chosen, "rejected": rej, "kind": kind})
    return out
