"""Number gate for Patra: every number in an answer must appear in the source document.

Handles Odia digits (୦-୯), ASCII digits, Indian grouping (1,00,000), decimals, ₹ and %.
Numbers are compared by value, so "୧୯,୦୦୦" == "19000" == "19,000".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ODIA_DIGITS = str.maketrans("୦୧୨୩୪୫୬୭୮୯०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "0123456789" * 3)  # Odia, Devanagari, Telugu
# a number: digits with optional , or . separators (Odia or ASCII digits)
_NUM = re.compile(r"[0-9୦-୯०-९౦-౯]+(?:[,.][0-9୦-୯०-९౦-౯]+)*")


def to_ascii(text: str) -> str:
    return text.translate(ODIA_DIGITS)


def numbers(text: str) -> list[str]:
    """Canonical numeric values found in text, e.g. '₹୧୯,୦୦୦' -> ['19000']."""
    out = []
    for m in _NUM.finditer(to_ascii(text)):
        tok = m.group(0)
        # comma is always a thousands separator in Indian usage; '.' is decimal only if followed by 1-2 digits at the end
        tok = tok.replace(",", "")
        if tok.count(".") > 1:  # dates like 12.05.2026 -> keep each part
            out.extend(p.lstrip("0") or "0" for p in tok.split("."))
            continue
        if "." in tok:
            whole, frac = tok.split(".")
            frac = frac.rstrip("0")
            tok = whole.lstrip("0") or "0"
            if frac:
                tok += "." + frac
        else:
            tok = tok.lstrip("0") or "0"
        out.append(tok)
    return out


@dataclass
class GateResult:
    ok: bool
    unsupported: list[str] = field(default_factory=list)  # numbers in the answer but not in the source
    answer_numbers: list[str] = field(default_factory=list)


_LIST_MARKER = re.compile(r"(?m)^\s*(?:[-*•]\s*)?[0-9୦-୯०-९౦-౯]{1,2}[.)]\s+")


def strip_list_markers(text: str) -> str:
    """Drop enumeration like '୧. ' or '2) ' at line starts; they are formatting, not facts."""
    return _LIST_MARKER.sub("", text)


def check(answer: str, source: str) -> GateResult:
    """Pass only if every number in the answer also appears in the source."""
    src = set(numbers(source))
    ans = numbers(strip_list_markers(answer))
    bad = [n for n in ans if n not in src]
    return GateResult(ok=not bad, unsupported=bad, answer_numbers=ans)


ABSTAIN_OR = "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ।"  # "This information is not in the given document."
