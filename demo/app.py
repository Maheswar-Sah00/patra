"""Patra demo: pick or paste an Odia notice, ask in Odia, get an answer whose every number is verified against the document.

Backends (env PATRA_BACKEND):
  hosted:<model>     an Adaption-hosted model via the Responses API (default hosted:glm-5.2)
  openai:<base_url>  any OpenAI-compatible server, e.g. llama.cpp serving the Patra GGUF on a laptop CPU
Run: python demo/app.py   (then open http://127.0.0.1:7860)
"""
from __future__ import annotations

import csv
import html
import json
import os
import re
import sys
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

sys.path.insert(0, ".")
load_dotenv(".env")
from patra.data import chunks, load_releases, split  # noqa: E402
from patra.fmt import build_prompt  # noqa: E402
from patra.metrics import is_abstain  # noqa: E402
from patra.numbers import ABSTAIN_OR, _NUM, check, numbers, strip_list_markers  # noqa: E402

BACKEND = os.environ.get("PATRA_BACKEND", "hosted:glm-5.2")


def ask_model(prompt: str) -> str:
    kind, target = BACKEND.split(":", 1)
    if kind == "hosted":
        from adaption import Adaption
        r = Adaption().responses.create(model=target, input=prompt, temperature=0.0, max_output_tokens=8000)
        return (r.output_text or "").strip()
    import requests
    r = requests.post(f"{target}/v1/chat/completions", timeout=300, json={
        "model": "patra", "temperature": 0, "max_tokens": 256, "messages": [{"role": "user", "content": prompt}]})
    return r.json()["choices"][0]["message"]["content"].split("</think>")[-1].strip()


def load_examples(n: int = 12) -> dict[str, str]:
    """A few real notices: CMO Odisha (via Forge) if available, else PIB test-pool excerpts."""
    ex = {}
    cmo = Path("data/raw/forge_cmo_all.csv")
    if cmo.exists():
        csv.field_size_limit(10**9)
        for r in csv.DictReader(cmo.open(encoding="utf-8")):
            t = (r.get("text") or "").strip()
            if len(t) > 400 and len(ex) < n // 2:
                ex[f"CMO Odisha · {t[:60]}…"] = t
    try:
        _, test = split(load_releases())
        for rel in sorted(test, key=lambda r: r["dt"], reverse=True):
            for c in chunks(rel)[:1]:
                if len(ex) >= n:
                    break
                ex[f"PIB {c['date']} · {c['title'][:60]}"] = c["text"]
    except Exception:  # noqa: BLE001
        pass
    return ex


EXAMPLES = load_examples()


def highlight(doc: str, nums: set[str]) -> str:
    """Mark every number in the document that the answer used."""
    out, last = [], 0
    for m in _NUM.finditer(doc):
        out.append(html.escape(doc[last:m.start()]))
        tok = m.group(0)
        hit = bool(set(numbers(tok)) & nums)
        out.append(f"<mark>{html.escape(tok)}</mark>" if hit else html.escape(tok))
        last = m.end()
    out.append(html.escape(doc[last:]))
    return "<div class='doc'>" + "".join(out).replace("\n", "<br>") + "</div>"


def run(doc: str, question: str):
    if not doc.strip() or not question.strip():
        return "Paste a notice and ask a question.", "", ""
    raw = ask_model(build_prompt(doc, question))
    gate = check(raw, doc)
    used = set(numbers(strip_list_markers(raw)))
    if is_abstain(raw):
        verdict = "<div class='ok'>Patra says this is not in the document. No guess.</div>"
        shown = ABSTAIN_OR
    elif gate.ok:
        chips = " ".join(f"<span class='chip ok'>✓ {n}</span>" for n in sorted(used)) or "<span class='chip'>no numbers</span>"
        verdict = f"<div class='ok'>Every number is in the document.</div>{chips}"
        shown = raw
    else:
        chips = " ".join(f"<span class='chip bad'>✗ {n}</span>" for n in gate.unsupported)
        verdict = (f"<div class='bad'>Blocked: the model wrote a number that is not in the document.</div>{chips}"
                   f"<details><summary>Show the blocked answer</summary>{html.escape(raw)}</details>")
        shown = ABSTAIN_OR + " (ଯାଞ୍ଚ ପାଇଁ ନିକଟସ୍ଥ ଅଫିସରେ ପଚାରନ୍ତୁ।)"  # "please check at the nearest office"
    return shown, verdict, highlight(doc, used & set(numbers(doc)))


CSS = """
:root{--bg:#16110d;--panel:#211913;--ink:#f3e9dc;--muted:#b9a58f;--accent:#e08a3c;--ok:#7fb069;--bad:#d9534f}
body,.gradio-container{background:var(--bg)!important;color:var(--ink)!important}
.doc{background:var(--panel);padding:14px;border-radius:10px;line-height:1.8;max-height:360px;overflow:auto}
mark{background:var(--accent);color:#16110d;padding:0 3px;border-radius:4px}
.ok{color:var(--ok);font-weight:600;margin:6px 0}.bad{color:var(--bad);font-weight:600;margin:6px 0}
.chip{display:inline-block;padding:2px 10px;margin:3px;border-radius:999px;border:1px solid var(--muted)}
.chip.ok{border-color:var(--ok)}.chip.bad{border-color:var(--bad)}
"""

with gr.Blocks(css=CSS, title="Patra · ପତ୍ର") as demo:
    gr.Markdown("# ପତ୍ର Patra\nAsk about a government notice in Odia. Every number in the answer is checked against the notice.")
    with gr.Row():
        with gr.Column():
            pick = gr.Dropdown(choices=list(EXAMPLES), label="Real notice (or paste your own below)")
            doc = gr.Textbox(lines=12, label="Notice / ଦସ୍ତାବିଜ")
            q = gr.Textbox(label="Question / ପ୍ରଶ୍ନ", placeholder="ଏହି ଯୋଜନାରେ କେତେ ଟଙ୍କା ମିଳିବ?")
            go = gr.Button("Ask Patra", variant="primary")
        with gr.Column():
            ans = gr.Textbox(label="Answer / ଉତ୍ତର", lines=4)
            verdict = gr.HTML()
            marked = gr.HTML()
    pick.change(lambda k: EXAMPLES.get(k, ""), pick, doc)
    go.click(run, [doc, q], [ans, verdict, marked])
    gr.Markdown(f"<small>Backend: `{BACKEND}` · Built with Adaption (Forge, Adaptive Data, AutoScientist)</small>")

if __name__ == "__main__":
    demo.launch()
