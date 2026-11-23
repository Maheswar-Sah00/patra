"""Collect PIB Bhubaneswar Odia press releases (clean Unicode, dated) for Patra.

Usage:
  python scripts/pib_scrape.py list 2026 11        # month listing -> data/raw/pib/list_2026_11.jsonl
  python scripts/pib_scrape.py fetch 2026 11       # fetch release bodies -> data/raw/pib/rel_2026_11.jsonl

Polite: 1 request every ~1.5 s, generic user agent, resumable.
Source credit: Press Information Bureau, Government of India (PIB Bhubaneswar).
"""
import json, re, sys, time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://www.pib.gov.in"
import os
REG = os.environ.get("PIB_REG", "21")  # 21 = PIB Bhubaneswar, 3 = PIB Delhi
LANG = os.environ.get("PIB_LANG", "18")  # 18 = Odia, 1 = English, 2 = Hindi
LIST_URL = f"{BASE}/allRel.aspx?reg={REG}&lang={LANG}"
OUT = Path("data/raw/pib" if LANG == "18" else f"data/raw/pib_{REG}_{LANG}")
OUT.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research dataset builder)"
ODIA = re.compile("[଀-୿]")
DATE_RE = re.compile(r"\d{1,2} [A-Za-z]{3} \d{4} \d{1,2}:\d{2} ?[AP]M")


def _get(url, **kw):
    for attempt in range(4):
        try:
            r = S.get(url, timeout=60, **kw)
            r.raise_for_status()
            time.sleep(1.5)
            return r
        except Exception as e:  # noqa: BLE001
            print("retry", attempt, url, str(e)[:120], flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed {url}")


def _form(soup):
    data = {i.get("name"): i.get("value", "") for i in soup.find_all("input", type="hidden") if i.get("name")}
    for sel in soup.find_all("select"):
        opt = sel.find("option", selected=True) or sel.find("option")
        if sel.get("name") and opt is not None:
            data[sel.get("name")] = opt.get("value")
    return data


def list_month(year, month):
    soup = BeautifulSoup(_get(LIST_URL).text, "lxml")
    data = _form(soup)
    data.update({
        "ctl00$ContentPlaceHolder1$ddlday": "0",
        "ctl00$ContentPlaceHolder1$ddlMonth": str(month),
        "ctl00$ContentPlaceHolder1$ddlYear": str(year),
        "ctl00$ContentPlaceHolder1$ddlMinistry": "0",
        "__EVENTTARGET": "ctl00$ContentPlaceHolder1$ddlMonth",
    })
    r = S.post(LIST_URL, data=data, timeout=90)
    r.raise_for_status()
    time.sleep(1.5)
    soup = BeautifulSoup(r.text, "lxml")
    rows, seen = [], set()
    for a in soup.find_all("a", href=True):
        m = re.search(r"PRID=(\d+)", a["href"])
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        rows.append({"prid": m.group(1), "title": a.get_text(" ", strip=True)})
    path = OUT / f"list_{year}_{month:02d}.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{year}-{month:02d}: {len(rows)} releases -> {path}")
    return rows


def parse_release(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    text = soup.get_text("\n", strip=True)
    date = DATE_RE.search(text)
    title = ""
    for tag in soup.find_all(["h2", "h3"]):
        t = tag.get_text(" ", strip=True)
        if len(ODIA.findall(t)) > 5:
            title = t
            break
    # keep the Odia body: block elements joined WITHOUT separators, so "₹୧୯,୦୦୦" stays one token
    lines, seen = [], set()
    for blk in soup.find_all(["p", "li", "h3", "h4", "td"]):
        if blk.find(["p", "li", "td"]):  # skip containers, take leaf blocks only
            continue
        t = re.sub(r"\s+", " ", blk.get_text("", strip=False)).strip()
        keep = len(ODIA.findall(t)) >= max(3, len(t) // 4) if LANG == "18" else len(t) >= 40
        if t and t not in seen and keep:
            seen.add(t)
            lines.append(t)
    return {"date": date.group(0) if date else None, "title": title, "body": "\n".join(lines)}


def fetch_month(year, month):
    lst = OUT / f"list_{year}_{month:02d}.jsonl"
    rows = [json.loads(l) for l in lst.open(encoding="utf-8")]
    cap = int(os.environ.get("PIB_MAX", "0"))
    if cap:
        rows = rows[::max(1, len(rows) // cap)][:cap]  # even sample across the month
    path = OUT / f"rel_{year}_{month:02d}.jsonl"
    done = set()
    if path.exists():
        done = {json.loads(l)["prid"] for l in path.open(encoding="utf-8")}
    with path.open("a", encoding="utf-8") as f:
        for i, row in enumerate(rows):
            if row["prid"] in done:
                continue
            url = f"{BASE}/PressReleasePage.aspx?PRID={row['prid']}&reg={REG}&lang={LANG}"
            rec = parse_release(_get(url).text)
            rec.update(prid=row["prid"], url=url, list_title=row["title"])
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 25 == 0:
                print(f"{year}-{month:02d} {i}/{len(rows)} {rec['date']} body={len(rec['body'])}", flush=True)
    print("done", path)


if __name__ == "__main__":
    cmd, y, m = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    {"list": list_month, "fetch": fetch_month}[cmd](y, m)
