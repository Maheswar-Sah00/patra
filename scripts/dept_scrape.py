"""Collect citizen-facing Odia notices (circulars, resolutions, guidelines) from Odisha department websites.

Since 1 Jan 2026 the Odisha government must do all official work in Odia, so 2026 notices are mostly Odia.
Each PDF is checked for real Odia text (Odia-script share of letters, via pypdf) BEFORE any Forge credits are spent:
the WCD lesson (Odia titles, English bodies) cost ~315 credits.

Output: data/raw/dept/<dept>/<file>.pdf and data/raw/dept/index.jsonl
  {dept, url, title, date, file, pages, odia_ratio}
Source credit: the respective departments of the Government of Odisha.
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

LISTINGS = {
    "ssepd": ["/or/guidelines", "/or/notifications/notification"],
    "panchayat": ["/or/notification/circulars-%26-office-order"],
    "health": ["/or/notifications/circulars", "/or/notification/resolution"],
    "agri": ["/or/notification/circulars-%26-office-order", "/or/notification/resolution"],
    "food": ["/or/notification/resolution", "/or/notifications/notice-office-order", "/or/publication/guidelines"],
    "fard": ["/or/notification/office-order"],
    "labour": ["/or/notification/circulars-%26-office-order", "/or/notification/notices", "/or/notification/resolution"],
    "sme": ["/or/notification/notices-circulars"],
    "stsc": ["/or/resolutions-circulars-all-data"],
    "dowr": ["/or/publication/guidelines-%26-resolutions"],
    # Added 27 Nov 2026 (probe of other department sites with the same Drupal template)
    "wcd": ["/or/notification/circular-%26-guidelines"],
    "excise": ["/or/notification/circulars", "/or/notification/notices"],
    "forest": ["/or/notification/office-orders/forest", "/or/notification/office-notifications/forest",
               "/or/notification/office-orders/others"],
    "works": ["/or/notification/circular-%26--office-memorandum", "/or/notification/office-order",
              "/or/notification/notification"],
    "sports": ["/or/notification/circular-%26--office-memorandum", "/or/notification/office-order",
               "/or/notification/resolution"],
    "energy": ["/or/notifications/circulars"],
    "msme": ["/or/notification/office-order"],
    "home": ["/or/notifications/home-office-order"],
}
ONLY = [d for d in sys.argv[2:]]  # optional: restrict to these departments
if ONLY:
    LISTINGS = {k: v for k, v in LISTINGS.items() if k in ONLY}
SINCE = sys.argv[1] if len(sys.argv) > 1 else "2025-01-01"
MAX_PAGES = 6
OUT = Path("data/raw/dept")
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
for dept, paths in LISTINGS.items():
    base = f"https://{dept}.odisha.gov.in"
    (OUT / dept).mkdir(exist_ok=True)
    for path in paths:
        for page in range(MAX_PAGES):
            try:
                r = S.get(f"{base}{path}?page={page}", timeout=60)
            except Exception as e:  # noqa: BLE001
                print(dept, path, "ERR", str(e)[:80], flush=True)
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
                fn = OUT / dept / re.sub(r"[^\w.-]", "_", unquote(url.rsplit("/", 1)[1]))[-120:]
                try:
                    pdf = S.get(url, timeout=120)
                    fn.write_bytes(pdf.content)
                except Exception as e:  # noqa: BLE001
                    print("  dl fail", url[-60:], str(e)[:60], flush=True)
                    continue
                pages, ratio = odia_ratio(fn)
                rec = {"dept": dept, "url": url, "title": re.sub(r"Download\(.*?\)", "", text).strip()[:300],
                       "date": date, "file": str(fn).replace("\\", "/"), "pages": pages, "odia_ratio": round(ratio, 3)}
                idx.write(json.dumps(rec, ensure_ascii=False) + "\n")
                idx.flush()
                new += 1
                time.sleep(1)
            print(f"{dept} {path} p{page}: {len(rows)} rows, {new} new", flush=True)
idx.close()
recs = [json.loads(l) for l in idx_path.open(encoding="utf-8")]
odia = [r for r in recs if r["odia_ratio"] >= 0.5]
print(f"total {len(recs)} pdfs; Odia (>=0.5): {len(odia)} files, {sum(r['pages'] for r in odia)} pages", flush=True)
