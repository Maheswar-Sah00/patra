"""Probe newly-found department sources (law, industries, it) and the deeper pages of
forest/home that dept_scrape.py's MAX_PAGES=6 cap missed. Computes odia_ratio via pypdf
BEFORE any Forge spend -- same discipline as dept_scrape.py. No credits used here.
Output: data/raw/dept/index_extra.jsonl
"""
import json
import re
import time
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

LISTINGS = {
    "law": ["/or/notification/circulars-%26-office-order", "/or/notification/office-order"],
    "industries": ["/or/notification/resolution"],
    "it": ["/or/notification/circulars", "/or/notifications/circulars"],
}
DEEPER = {
    "forest": ("/or/notification/office-notifications/forest", 6, 8),
    "home": ("/or/notifications/home-office-order", 6, 22),
}
OUT = Path("data/raw/dept")
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research dataset builder)"
DATE = re.compile(r"(\d{2})[/-](\d{2})[/-](\d{4})")
ODIA = re.compile(r"[଀-୿]")
LETTER = re.compile(r"[A-Za-z଀-୿]")


def odia_ratio(path):
    try:
        r = PdfReader(str(path))
        txt = "".join((p.extract_text() or "") for p in r.pages[:3])
        letters = len(LETTER.findall(txt))
        return len(r.pages), (len(ODIA.findall(txt)) / letters if letters else 0.0)
    except Exception:  # noqa: BLE001
        return 0, 0.0


existing = set()
for f in ["index.jsonl", "index_new.jsonl"]:
    p = OUT / f
    if p.exists():
        existing |= {json.loads(l)["url"] for l in p.open(encoding="utf-8")}

out_path = OUT / "index_extra.jsonl"
seen = {json.loads(l)["url"] for l in out_path.open(encoding="utf-8")} if out_path.exists() else set()
out = out_path.open("a", encoding="utf-8")


def scrape(dept, path, start_page, end_page):
    base = f"https://{dept}.odisha.gov.in"
    (OUT / dept).mkdir(parents=True, exist_ok=True)
    new = 0
    for page in range(start_page, end_page + 1):
        try:
            r = S.get(f"{base}{path}?page={page}", timeout=60)
        except Exception as e:  # noqa: BLE001
            print(dept, path, page, "ERR", str(e)[:80], flush=True)
            continue
        time.sleep(1.5)
        soup = BeautifulSoup(r.text, "lxml")
        rows = [tr for tr in soup.find_all("tr") if tr.find("a", href=re.compile(r"\.pdf$", re.I))]
        if not rows:
            break
        for tr in rows:
            a = tr.find("a", href=re.compile(r"\.pdf$", re.I))
            url = urljoin(base, a["href"])
            if url in existing or url in seen:
                continue
            seen.add(url)
            text = tr.get_text(" ", strip=True)
            m = DATE.search(text)
            date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
            fn = OUT / dept / re.sub(r"[^\w.-]", "_", unquote(url.rsplit("/", 1)[1]))[-120:]
            try:
                pdf = S.get(url, timeout=120)
                time.sleep(1.5)
                if not pdf.ok or pdf.content[:4] != b"%PDF":
                    continue
                fn.write_bytes(pdf.content)
            except Exception as e:  # noqa: BLE001
                print(dept, url, "DL ERR", str(e)[:80], flush=True)
                continue
            pages, ratio = odia_ratio(fn)
            rec = {"dept": dept, "url": url, "title": text, "date": date, "file": str(fn), "pages": pages, "odia_ratio": round(ratio, 3)}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            new += 1
    print(dept, path, f"-> {new} new pdfs", flush=True)


for dept, paths in LISTINGS.items():
    for path in paths:
        scrape(dept, path, 0, 8)

for dept, (path, start, end) in DEEPER.items():
    scrape(dept, path, start, end)

print("done")
