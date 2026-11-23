"""Load PIB Odia releases, split by date, and cut them into document excerpts."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

RAW = Path("data/raw/pib")
CUTOFF = datetime(2026, 9, 1)  # train: before; test pool: on/after
ODIA = re.compile("[଀-୿]")
BOILER = ("ପୋଷ୍ଟ କରାଯିବା ଦିନାଙ୍କ", "***", "PIB")  # posting-date line etc.


def parse_date(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.replace(" ", "")
    for fmt in ("%d%b%Y%I:%M%p",):
        try:
            return datetime.strptime(s.title(), fmt)
        except ValueError:
            pass
    return None


def load_releases() -> list[dict]:
    out, seen = [], set()
    for f in sorted(RAW.glob("rel_*.jsonl")):
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            if r["prid"] in seen:
                continue
            seen.add(r["prid"])
            r["dt"] = parse_date(r.get("date"))
            body = [l for l in r["body"].split("\n") if not any(b in l for b in BOILER)]
            r["body"] = "\n".join(body).strip()
            if r["dt"] and len(ODIA.findall(r["body"])) > 200:
                out.append(r)
    return out


def split(releases: list[dict]) -> tuple[list[dict], list[dict]]:
    train = [r for r in releases if r["dt"] < CUTOFF]
    test = [r for r in releases if r["dt"] >= CUTOFF]
    return train, test


def chunks(release: dict, max_chars: int = 2200, min_chars: int = 500) -> list[dict]:
    """Group paragraphs into excerpts of <= max_chars. Each excerpt keeps the release title as its first line."""
    title = release.get("list_title") or release.get("title") or ""
    paras = [p for p in release["body"].split("\n") if p.strip() and p.strip() != title.strip()]
    out, cur = [], []
    for p in paras:
        if cur and len("\n".join(cur)) + len(p) > max_chars:
            out.append(cur)
            cur = []
        cur.append(p)
    if cur:
        out.append(cur)
    res = []
    for i, c in enumerate(out):
        text = (title + "\n" + "\n".join(c)).strip()
        if len(text) >= min_chars:
            res.append({"doc_id": f"{release['prid']}-{i}", "prid": release["prid"], "date": release["dt"].strftime("%Y-%m-%d"),
                        "url": release["url"], "title": title, "text": text})
    return res
