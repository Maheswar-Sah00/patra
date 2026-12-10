"""Collect citizen-facing Odia notices from Odisha DISTRICT collectorate sites (<district>.odisha.gov.in),
a source never scraped before (18 state departments + CMO were; districts weren't).
Same Odia-mandate logic as dept_scrape.py: 2026 notices are mostly Odia. odia_ratio computed via
pypdf BEFORE any Forge spend -- the WCD lesson (Odia titles, English bodies cost ~315 credits).

Output: data/raw/district/<district>/*.pdf and data/raw/district/index.jsonl
  {district, url, title, date, file, pages, odia_ratio}
Source credit: the respective District Collectorates, Government of Odisha.
"""
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

DISTRICTS_HIT = ["khordha", "puri", "ganjam", "sambalpur", "kalahandi", "balangir", "boudh",
                  "jagatsinghpur", "jharsuguda", "nabarangpur", "nuapada", "rayagada", "subarnapur"]
PATH = "/notices/notifications"
SINCE = sys.argv[1] if len(sys.argv) > 1 else "2025-01-01"
MAX_PAGES = 15
OUT = Path("data/raw/district")
OUT.mkdir(parents=True, exist_ok=True)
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


idx_path = OUT / "index.jsonl"
seen = {json.loads(l)["url"] for l in idx_path.open(encoding="utf-8")} if idx_path.exists() else set()
idx = idx_path.open("a", encoding="utf-8")

for d in DISTRICTS_HIT:
    base = f"https://{d}.odisha.gov.in"
    (OUT / d).mkdir(exist_ok=True)
    for page in range(MAX_PAGES):
        try:
            r = S.get(f"{base}{PATH}?page={page}", timeout=30)
        except Exception as e:  # noqa: BLE001
            print(d, page, "ERR", str(e)[:80], flush=True)
            break
        time.sleep(1.5)
        soup = BeautifulSoup(r.text, "lxml")
        rows = [tr for tr in soup.find_all("tr") if tr.find("a", href=re.compile(r"\.pdf$", re.I))]
        if not rows:
            break
        new = 0
        for tr in rows:
            a = tr.find("a", href=re.compile(r"\.pdf$", re.I))
            url = urljoin(base, a["href"])
            text = tr.get_text(" ", strip=True)
            m = DATE.search(text)
            date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
            if url in seen or (date and date < SINCE):
                continue
            seen.add(url)
            fn = OUT / d / re.sub(r"[^\w.-]", "_", unquote(url.rsplit("/", 1)[1]))[-120:]
            try:
                pdf = S.get(url, timeout=60)
                time.sleep(1.5)
                if not pdf.ok or pdf.content[:4] != b"%PDF":
                    continue
                fn.write_bytes(pdf.content)
            except Exception as e:  # noqa: BLE001
                print(d, url, "DL ERR", str(e)[:80], flush=True)
                continue
            pages, ratio = odia_ratio(fn)
            rec = {"district": d, "url": url, "title": text, "date": date, "file": str(fn), "pages": pages, "odia_ratio": round(ratio, 3)}
            idx.write(json.dumps(rec, ensure_ascii=False) + "\n")
            idx.flush()
            new += 1
        print(d, f"page {page}: {new} new", flush=True)

print("done")
