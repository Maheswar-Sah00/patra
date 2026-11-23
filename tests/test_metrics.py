from patra.metrics import bootstrap, is_abstain, score_item, summarize
from patra.numbers import ABSTAIN_OR

DOC = "ଯୋଜନାରେ ୫,୦୦୦ ହିତାଧିକାରୀ ମାସିକ ₹୧,୦୦୦ ପାଇବେ।"


def item(answerable, gold, pred):
    return {"document": DOC, "answerable": answerable, "gold": gold, "pred": pred}


def test_abstain_detection():
    assert is_abstain(ABSTAIN_OR)
    assert not is_abstain("₹୧,୦୦୦ ମିଳିବ")


def test_correct_numeric_answer():
    s = score_item(item(True, "₹୧,୦୦୦", "ମାସିକ ₹1,000 ମିଳିବ"))
    assert s["numeric_correct"] and not s["number_error"] and not s["abstained"]


def test_invented_number_counts_as_error():
    s = score_item(item(True, "₹୧,୦୦୦", "ମାସିକ ₹୧,୫୦୦ ମିଳିବ"))
    assert s["number_error"] and not s["numeric_correct"]


def test_summary_rates():
    scored = [
        score_item(item(True, "₹୧,୦୦୦", "₹୧,୦୦୦")),        # correct
        score_item(item(True, "₹୧,୦୦୦", "₹୨,୦୦୦")),        # number error
        score_item(item(True, "₹୧,୦୦୦", ABSTAIN_OR)),      # over-refusal
        score_item(item(False, None, ABSTAIN_OR)),         # correct abstain
        score_item(item(False, None, "₹୩,୦୦୦ ମିଳିବ")),     # should abstain, invents
    ]
    m = summarize(scored)
    assert abs(m["number_errors_per_100_answers"] - 200 / 3) < 1e-9  # 3 answers given, 2 with bad numbers
    assert m["numeric_accuracy"] == 1 / 3
    assert m["abstain_recall"] == 0.5
    assert m["over_refusal"] == 1 / 3
    assert m["abstain_precision"] == 0.5
    ci = bootstrap(scored, b=200)
    assert ci["ci95"]["over_refusal"][0] <= m["over_refusal"] <= ci["ci95"]["over_refusal"][1]
