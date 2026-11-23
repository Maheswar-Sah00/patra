"""Download Odisha Chief Minister's Office Odia press releases (PDF) with titles and dates.

Source: https://cm.odisha.gov.in/or/media-library/press-release (credit: Chief Minister's Office, Government of Odisha).
Output: data/raw/cmo/<date>_<n>.pdf + data/raw/cmo/index.jsonl
"""
import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://cm.odisha.gov.in"
OUT = Path("data/raw/cmo")
OUT.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research dataset builder)"
DATE = re.compile(r"(\d{2})-(\d{2})-(\d{4})")

index = []
for page in range(0, 10):
    r = S.get(f"{BASE}/or/media-library/press-release?page={page}", timeout=60)
    time.sleep(1.5)
    soup = BeautifulSoup(r.text, "lxml")
    links = [a for a in soup.find_all("a", href=True) if a["href"].lower().endswith(".pdf")]
    if not links:
        break
    for a in links:
        row = a.find_parent(["tr", "li", "div"])
        text = row.get_text(" ", strip=True) if row else ""
        m = DATE.search(text)
        date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
        title = re.sub(r"^\d+\s+", "", text.split(m.group(0))[0]).strip() if m else text
        url = a["href"] if a["href"].startswith("http") else BASE + a["href"]
        index.append({"url": url, "date": date, "title": title})
    print(f"page {page}: {len(links)} pdfs", flush=True)

seen = set()
with open(OUT / "index.jsonl", "w", encoding="utf-8") as f:
    for i, it in enumerate(index):
        if it["url"] in seen:
            continue
        seen.add(it["url"])
        path = OUT / f"{it['date']}_{i:03d}.pdf"
        if not path.exists():
            b = S.get(it["url"], timeout=60)
            time.sleep(1.5)
            if b.ok and b.content[:4] == b"%PDF":
                path.write_bytes(b.content)
            else:
                print("skip", it["url"], b.status_code)
                continue
        it["file"] = str(path)
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
print("saved", len(seen), "releases")
