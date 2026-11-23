import random

from patra.numbers import ABSTAIN_OR, check
from patra.pairs import make_pairs, perturb_number

DOC = "ଯୋଜନାରେ ୫,୦୦୦ ହିତାଧିକାରୀ ମାସିକ ₹୧,୦୦୦ ପାଇବେ। ଏହା ୨୦୨୬ରୁ ଲାଗୁ।"


def test_perturbed_number_fails_gate_and_keeps_script():
    rng = random.Random(1)
    ans = "ମାସିକ ₹୧,୦୦୦ ମିଳିବ।"
    p = perturb_number(ans, DOC, rng)
    assert p and p != ans
    assert not check(p, DOC).ok  # the rejected answer must contain an unsupported number
    assert any("୦" <= ch <= "୯" for ch in p)  # stays in Odia digits


def test_years_are_not_perturbed():
    assert perturb_number("୨୦୨୬ରୁ ଲାଗୁ", DOC, random.Random(0)) is None


def test_make_pairs_kinds():
    rows = [
        {"document": DOC, "question": "କେତେ ଟଙ୍କା?", "answer": "ମାସିକ ₹୧,୦୦୦", "answerable": True},
        {"document": "ଏହା ଏକ ସମ୍ମିଳନୀ ବିଷୟରେ।", "question": "କେତେ ଟଙ୍କା?", "answer": ABSTAIN_OR, "answerable": False},
    ]
    pairs = make_pairs(rows, seed=3)
    kinds = {p["kind"] for p in pairs}
    assert "false_refusal" in kinds and "number_swap" in kinds and "invented" in kinds
    for p in pairs:
        assert p["chosen"] != p["rejected"]
        if p["kind"] == "invented":
            assert not check(p["rejected"], p["document"]).ok
