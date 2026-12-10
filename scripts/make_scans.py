"""Render training excerpts (Odia text with known QA) as degraded scanned pages, one excerpt per page, into an image-only
PDF for Forge. The real department scans fail on OCR noise; this produces the same noise while every number stays known.

Usage: python scripts/make_scans.py <n> <seed> <out.pdf> [light|medium|heavy|mix|lm] [retry]
Writes <out.pdf> (image-only) and <out>.jsonl (page i -> doc_id, prid, clean text, render params).
Pool: training excerpts only (PIB train QA, CMO/WCD train QA, PIB hard negatives); validation releases excluded.
Odia needs complex shaping (conjuncts), so pages are laid out by headless Chrome (Nirmala UI), not Pillow.
"""
import html
import io
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageFilter, ImageOps

n, seed, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
TIER = sys.argv[4] if len(sys.argv) > 4 else "lm"  # light | medium | heavy | mix | lm (light+medium)
rng = random.Random(seed)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
val = {json.loads(l)["prid"] for l in open("data/train/sft_val.jsonl", encoding="utf-8")}
used = set()
for p in Path("data/scans").glob("*.jsonl"):  # never re-render an excerpt already scanned in an earlier batch
    used |= {json.loads(l)["doc_id"] for l in p.open(encoding="utf-8")}

docs = {}
for f in ["train_gemma", "train_deepseek", "train_cmo", "train_wcd", "hardneg_pib_train", "train_gemma_band", "train_gemma_band2", "train_gemma_band3", "train_gemma_band4", "train_gemma_band5"]:
    for l in (open(f"data/qa/{f}.jsonl", encoding="utf-8") if Path(f"data/qa/{f}.jsonl").exists() else []):
        r = json.loads(l)
        if r["prid"] not in val and r["doc_id"] not in used and len(r["text"]) >= 600:
            docs.setdefault(r["doc_id"], {k: r[k] for k in ("doc_id", "prid", "text")} | {"title": r.get("title", "")})
if len(sys.argv) > 5 and sys.argv[5] == "retry":
    # second chance for excerpts scanned before whose pages gave no usable row (mostly the heavy tier, where Forge
    # invented text): re-render them at this tier. Rows built from the new page carry this batch's name.
    kept = set()
    for f in ("data/qa/train_scans.jsonl", "data/qa/hardneg_scans.jsonl"):
        kept |= {json.loads(l)["doc_id"] for l in open(f, encoding="utf-8")}
    retried = {json.loads(l)["doc_id"] for p in Path("data/scans").glob("r*.jsonl") for l in p.open(encoding="utf-8")}
    docs = {}
    for f in ["train_gemma", "train_deepseek", "train_cmo", "train_wcd", "hardneg_pib_train", "train_gemma_band", "train_gemma_band2", "train_gemma_band3", "train_gemma_band4", "train_gemma_band5"]:
        for l in open(f"data/qa/{f}.jsonl", encoding="utf-8"):
            r = json.loads(l)
            if r["prid"] not in val and r["doc_id"] in used and r["doc_id"] not in kept | retried and len(r["text"]) >= 600:
                docs.setdefault(r["doc_id"], {k: r[k] for k in ("doc_id", "prid", "text")} | {"title": r.get("title", "")})
    print(f"retry pool: {len(docs)} excerpts whose earlier scans gave no usable row")
if len(sys.argv) > 5 and sys.argv[5] == "numeric":  # only excerpts with at least one numeric answer
    import re
    num = {r["doc_id"] for f in Path("data/qa").glob("train_gemma_band*.jsonl") for r in map(json.loads, f.open(encoding="utf-8"))
           if r.get("answerable", True) and re.search(r"d", str(r.get("answer") or ""))}
    docs = {k: v for k, v in docs.items() if k in num}
    print(f"numeric pool: {len(docs)}")
if os.environ.get("ONLY"):  # explicit list of excerpt ids (re-scans and short excerpts)
    ids = set(Path(os.environ["ONLY"]).read_text(encoding="utf-8").split())
    docs = {}
    for f in Path("data/qa").glob("*.jsonl"):
        for r in map(json.loads, f.open(encoding="utf-8")):
            if f.stem.startswith(("train_", "hardneg_pib_train")) and "scans" not in f.stem and not f.stem.endswith("_raw") and r["doc_id"] in ids and r["prid"] not in val:
                docs.setdefault(r["doc_id"], {k: r[k] for k in ("doc_id", "prid", "text")} | {"title": r.get("title", "")})
pick = [docs[k] for k in rng.sample(sorted(docs), min(n, len(docs)))]

HEAD = ["ଓଡ଼ିଶା ସରକାର", "ସୂଚନା ଓ ଲୋକ ସମ୍ପର୍କ ବିଭାଗ", "ବିଜ୍ଞପ୍ତି"]
pages, meta = [], []
for i, d in enumerate(pick):
    # Severity: light = clean office scan (pilot: Forge char similarity 0.985); medium/heavy = photocopied notices.
    tier = (rng.choices(["light", "medium", "heavy"], [0.3, 0.4, 0.3])[0] if TIER == "mix" else
            rng.choices(["light", "medium"], [0.4, 0.6])[0] if TIER == "lm" else TIER)  # lm: no heavy (Forge invents text)
    S = {"light": dict(rot=1.8, blur=(0.3, 1.1), scale=[1.4, 1.7, 2.0], jpeg=[45, 60, 75], speck=0, bleed=0, gamma=1.0),
         "medium": dict(rot=2.5, blur=(0.9, 1.4), scale=[1.0, 1.2], jpeg=[25, 35, 45], speck=0.002, bleed=0.08, gamma=1.6),
         # heavy v1 (scale 0.8-0.95, blur 1.2-1.8, stroke thickening) was illegible even to a person: recalibrated
         "heavy": dict(rot=3.5, blur=(1.1, 1.5), scale=[1.0, 1.1], jpeg=[18, 25], speck=0.005, bleed=0.18,
                       gamma=1.9)}[tier]
    p = {"tier": tier, "font": rng.choice([14, 15, 16, 17]), "lh": rng.choice([1.45, 1.6, 1.75]),
         "rot": round(rng.uniform(-S["rot"], S["rot"]), 2), "blur": round(rng.uniform(*S["blur"]), 2),
         "noise": rng.choice([0, 8, 14, 20]), "jpeg": rng.choice(S["jpeg"]), "dpi_scale": rng.choice(S["scale"]),
         "speck": S["speck"], "bleed": S["bleed"], "gamma": S["gamma"], "header": rng.random() < 0.6}
    body = "".join(f"<p>{html.escape(x)}</p>" for x in d["text"].split("\n") if x.strip())
    head = (f"<div style='text-align:center;font-weight:bold'>{'<br>'.join(HEAD)}</div><hr>" if p["header"] else "")
    pages.append(f"<section style='font-size:{p['font']}px;line-height:{p['lh']}'>{head}{body}</section>")
    meta.append({"page": i, **d, "render": p})

doc = ("<html><head><meta charset='utf-8'><style>@page{size:A4;margin:18mm 16mm}"
       "body{font-family:'Nirmala UI';color:#111;margin:0} p{margin:0 0 .5em}"
       "section{height:255mm;overflow:hidden;page-break-after:always;break-after:page}</style></head>"
       "<body>" + "".join(pages) +
       # shrink the font of any excerpt that does not fit its page, so page i is always excerpt i, text complete
       "<script>for(const s of document.querySelectorAll('section')){let f=parseFloat(s.style.fontSize);"
       "while(s.scrollHeight>s.clientHeight+1&&f>9){f-=0.5;s.style.fontSize=f+'px'}}</script></body></html>")
with tempfile.TemporaryDirectory() as td:
    src, pdf = Path(td) / "s.html", Path(td) / "s.pdf"
    src.write_text(doc, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", src.as_uri()], check=True, capture_output=True, timeout=300)
    clean = pdfium.PdfDocument(str(pdf))
    if len(clean) != len(pick):  # an excerpt overflowed onto a second page: page i would no longer be excerpt i
        sys.exit(f"page count {len(clean)} != excerpts {len(pick)}; lower the font size")
    imgs = []
    for i in range(len(clean)):  # sequential: pypdfium2 is not thread-safe
        p = meta[i]["render"]
        im = clean[i].render(scale=p["dpi_scale"]).to_pil().convert("L")
        if p.get("bleed"):  # show-through of the reverse side: the next page, mirrored and faded
            back = clean[(i + 1) % len(clean)].render(scale=p["dpi_scale"]).to_pil().convert("L")
            back = ImageOps.mirror(back).resize(im.size)
            im = ImageChops.darker(im, back.point(lambda v: 255 - int((255 - v) * p["bleed"])))
        if p.get("gamma", 1.0) != 1.0:  # photocopy: strokes thicken and darken, light greys drop out
            im = im.point(lambda v: int(255 * (v / 255) ** p["gamma"]))
        if p.get("speck"):  # toner specks
            px = im.load()
            for _ in range(int(im.size[0] * im.size[1] * p["speck"] / 10)):
                x, y = rng.randrange(im.size[0] - 3), rng.randrange(im.size[1] - 3)
                for dx in range(rng.randint(1, 3)):
                    px[x + dx, y] = 40
        im = im.rotate(p["rot"], resample=Image.BICUBIC, expand=True, fillcolor=255)
        im = im.filter(ImageFilter.GaussianBlur(p["blur"]))
        if p["noise"]:
            noise = Image.effect_noise(im.size, p["noise"])
            im = Image.blend(im, noise, 0.12)
        b = io.BytesIO()
        im.save(b, "JPEG", quality=p["jpeg"])
        imgs.append(Image.open(io.BytesIO(b.getvalue())).convert("L"))
    clean.close()
out.parent.mkdir(parents=True, exist_ok=True)
imgs[0].save(out, "PDF", save_all=True, append_images=imgs[1:], resolution=150)
with open(out.with_suffix(".jsonl"), "w", encoding="utf-8") as f:
    for m in meta:
        f.write(json.dumps(m, ensure_ascii=False) + "\n")
print(f"{len(imgs)} scanned pages -> {out}")
