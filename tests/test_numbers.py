from patra.numbers import check, numbers, to_ascii


def test_odia_digits_equal_ascii():
    assert numbers("₹୧୯,୦୦୦ କୋଟି") == ["19000"]
    assert numbers("19,000") == ["19000"]
    assert to_ascii("୨୦୨୬") == "2026"


def test_indian_grouping():
    assert numbers("₹1,00,000") == ["100000"]
    assert numbers("୧,୦୦,୦୦୦ ଟଙ୍କା") == ["100000"]


def test_decimals_and_percent():
    assert numbers("3.5%") == ["3.5"]
    assert numbers("୩.୫୦ ପ୍ରତିଶତ") == ["3.5"]


def test_dates_split():
    assert numbers("09.11.2026") == ["9", "11", "2026"]


def test_gate_passes_when_numbers_in_source():
    src = "ପିଏମ୍‌-କିଷାନ ଯୋଜନାର ୨୪ତମ କିସ୍ତି ବାବଦରେ ପ୍ରାୟ ₹୧୯,୦୦୦ କୋଟି ସହାୟତା"
    assert check("24th instalment of about ₹19,000 crore", src).ok
    assert check("୨୪ତମ କିସ୍ତିରେ ₹୧୯,୦୦୦ କୋଟି", src).ok


def test_gate_blocks_invented_number():
    src = "ପ୍ରାୟ ₹୧୯,୦୦୦ କୋଟି ସହାୟତା"
    r = check("₹୨୦,୦୦୦ କୋଟି ସହାୟତା", src)
    assert not r.ok and r.unsupported == ["20000"]


def test_list_markers_ignored_but_facts_checked():
    src = "pension of ₹1,000 per month"
    assert check("୧. ଭାଷା ସରଳ\n୨. ମାସିକ ₹୧,୦୦୦", src).ok
    assert not check("୧. ମାସିକ ₹୧,୨୦୦", src).ok


def test_answer_without_numbers_passes():
    assert check("ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ।", "କିଛି ପାଠ").ok


def test_devanagari_and_telugu_digits():
    assert numbers("₹१९,०००") == ["19000"]
    assert numbers("₹౧౯,౦౦౦") == ["19000"]
    assert check("₹19,000", "राशि ₹१९,००० है").ok
