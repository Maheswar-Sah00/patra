"""Cheap language triage for scanned PDFs before paying Forge: render page 1 (and the middle page) and ask a hosted
vision model which language the body text is in. Adds "lang" to data/raw/dept/index.jsonl -> data/raw/dept/triage.jsonl.
(Lesson: WCD and SSEPD notices with Odia titles were English inside.)"""
import base64
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pypdfium2 as pdfium
from dotenv import load_dotenv

load_dotenv(".env")
from adaption import Adaption  # noqa: E402

c = Adaption()
ASK = ("What language is the main body text of this government document page written in? "
       "Answer with one word: Odia, English, Hindi or Mixed.")


def page_img(path, i):
    pdf = pdfium.PdfDocument(path)
    img = pdf[min(i, len(pdf) - 1)].render(scale=1.0).to_pil().convert("L")
    b = io.BytesIO()
    img.save(b, "JPEG", quality=60)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def ask(u):
    r = c.responses.create(model="gemma-4-31b-it", max_output_tokens=300, input=[{"role": "user", "content": [
        {"type": "input_text", "text": ASK}, {"type": "input_image", "image_url": u}]}])
    t = (r.output_text or "").strip().lower()
    return next((k for k in ("odia", "english", "hindi", "mixed") if k in t), "unknown")


def work(rec):
    try:
        langs = [ask(page_img(rec["file"], 0))]
        if rec["pages"] > 2:
            langs.append(ask(page_img(rec["file"], rec["pages"] // 2)))
        lang = langs[0] if len(set(langs)) == 1 else "mixed"
    except Exception as e:  # noqa: BLE001
        lang = "error:" + str(e)[:60]
    return {**rec, "lang": lang}


SRC = sys.argv[1] if len(sys.argv) > 1 else "data/raw/dept/index.jsonl"
DST = sys.argv[2] if len(sys.argv) > 2 else "data/raw/dept/triage.jsonl"
recs = [json.loads(l) for l in open(SRC, encoding="utf-8")]
recs = [r for r in recs if r["pages"] > 0]
with ThreadPoolExecutor(2) as ex:
    out = list(ex.map(work, recs))
with open(DST, "w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter  # noqa: E402
cnt, pages = Counter(r["lang"] for r in out), Counter()
for r in out:
    pages[r["lang"]] += r["pages"]
print("files", dict(cnt), "pages", dict(pages), flush=True)
sys.exit(0)
