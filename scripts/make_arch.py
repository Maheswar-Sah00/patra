"""Write posts/patra_architecture.excalidraw (open at excalidraw.com -> Open, then Export image -> PNG)."""
import json, random
R = random.Random(7)
els = []
def base(t, i, x, y, w, h, **k):
    e = {"type": t, "id": i, "x": x, "y": y, "width": w, "height": h, "angle": 0, "strokeColor": k.get("stroke", "#1e1e1e"),
         "backgroundColor": k.get("bg", "transparent"), "fillStyle": "solid", "strokeWidth": k.get("sw", 2),
         "strokeStyle": k.get("style", "solid"), "roughness": 1, "opacity": k.get("op", 100), "groupIds": [], "frameId": None,
         "roundness": {"type": 3} if t in ("rectangle",) else ({"type": 2} if t == "arrow" else None),
         "seed": R.randrange(1, 2**31), "version": 1, "versionNonce": R.randrange(1, 2**31), "isDeleted": False,
         "boundElements": [], "updated": 1, "link": None, "locked": False}
    els.append(e); return e
def text(i, x, y, s, size, color="#1e1e1e", container=None, w=None, h=None):
    lines = s.split("\n")
    w = w or max(len(l) for l in lines) * size * 0.55; h = h or len(lines) * size * 1.25
    e = base("text", i, x, y, w, h, stroke=color)
    e.update({"text": s, "originalText": s, "fontSize": size, "fontFamily": 5, "textAlign": "center" if container else "left",
              "verticalAlign": "middle" if container else "top", "containerId": container, "lineHeight": 1.25, "autoResize": True,
              "baseline": int(size)})
    return e
def box(i, x, y, w, h, label, size, bg, stroke, t="rectangle", sw=2):
    b = base(t, i, x, y, w, h, bg=bg, stroke=stroke, sw=sw)
    lines = label.split("\n"); th = len(lines) * size * 1.25; tw = w - 20
    text(i + "_t", x + 10, y + (h - th) / 2, label, size, container=i, w=tw, h=th)
    b["boundElements"].append({"type": "text", "id": i + "_t"})
def arrow(i, pts, color, dashed=False, label=None):
    x0, y0 = pts[0]; rel = [[px - x0, py - y0] for px, py in pts]
    xs = [p[0] for p in rel]; ys = [p[1] for p in rel]
    a = base("arrow", i, x0, y0, max(xs) - min(xs), max(ys) - min(ys), stroke=color, style="dashed" if dashed else "solid")
    a.update({"points": rel, "startBinding": None, "endBinding": None, "startArrowhead": None, "endArrowhead": "arrow",
              "lastCommittedPoint": None, "elbowed": False})
    if label:
        mx, my = pts[len(pts) // 2]
        text(i + "_l", mx + 6, my - 22, label, 16, color)
OR, ORD, ORF = "#ea580c", "#9a3412", "#ffc078"
base("rectangle", "zone", 285, 105, 590, 505, bg="#ffd8a8", stroke=OR, sw=4, op=45)
text("title", 250, 20, "Patra: Odia government-notice assistant", 32)
text("sub", 330, 64, "Adaption at the core: data in, open model out", 22, ORD)
text("h1", 40, 115, "1. Real documents", 20, "#92400e")
box("s1", 20, 150, 230, 75, "PIB Odia press releases\n3,168 (Jan-Nov 2026)", 18, "#fff3bf", "#b45309")
box("s2", 20, 245, 230, 75, "Odisha CMO\nOdia PDFs", 18, "#fff3bf", "#b45309")
box("s3", 20, 340, 230, 75, "Odisha WCD\nscheme documents", 18, "#fff3bf", "#b45309")
text("zl", 420, 122, "2. ADAPTION (the core)", 26, ORD)
box("forge", 310, 170, 255, 95, "Forge\nOdia PDF -> clean text\n(0 vs 82 garbled)", 18, ORF, "#c2410c")
box("hosted", 595, 170, 255, 95, "Hosted models\nwrite Odia Q&A + hard\n'not in notice' questions", 18, ORF, "#c2410c")
box("adapt", 310, 295, 255, 95, "Adaptive Data\nrewrite + dedupe\n7,511 SFT rows", 18, ORF, "#c2410c")
box("trans", 595, 295, 255, 95, "Translate\nHindi + Telugu\ncontrol models", 18, ORF, "#c2410c")
box("auto", 310, 420, 540, 100, "AutoScientist: fine-tuning search\nSFT + DPO (16,006 preference pairs) -> 12 Qwen3.5 models", 20, "#fd7e14", ORD, sw=3)
text("zn", 315, 545, "Training runs are free on Adaption; credits pay for data jobs", 18, ORD)
arrow("a1", [(250, 282), (310, 217)], "#c2410c")
arrow("a0", [(250, 187), (275, 160), (575, 160), (595, 190)], "#c2410c", dashed=True)
arrow("a2", [(437, 265), (437, 295)], "#c2410c")
arrow("a3", [(680, 265), (565, 340)], "#c2410c")
arrow("a4", [(437, 390), (437, 420)], ORD)
arrow("a5", [(722, 390), (722, 420)], ORD)
text("h3", 40, 448, "Rules in code", 20, "#9f1239")
box("code", 20, 480, 230, 110, "Number gate + audit\nevery number must\nappear in the notice", 18, "#ffc9c9", "#be123c")
arrow("a6", [(250, 520), (280, 520), (280, 350), (310, 350)], "#be123c", label="audit")
text("h4", 915, 115, "3. Product", 20, "#166534")
box("model", 905, 150, 270, 95, "Patra 2B / 4B LoRA\nopen weights\nHugging Face + Kaggle", 18, "#b2f2bb", "#15803d")
arrow("a7", [(850, 470), (878, 470), (878, 197), (905, 197)], "#15803d")
box("app", 905, 275, 270, 95, "Offline laptop app\npaste a notice,\nask in Odia", 18, "#d3f9d8", "#15803d")
arrow("a8", [(1040, 245), (1040, 275)], "#15803d")
box("gate", 935, 395, 210, 120, "Number\ngate", 18, "#ffc9c9", "#be123c", t="diamond")
arrow("a9", [(1040, 370), (1040, 395)], "#15803d")
box("out", 905, 540, 270, 95, "Answer in Odia\nwith exact numbers,\nor 'not in the notice'", 18, "#b2f2bb", "#15803d")
arrow("a10", [(1040, 515), (1040, 540)], "#15803d")
arrow("a11", [(135, 590), (135, 640), (890, 640), (890, 455), (935, 455)], "#be123c", dashed=True)
box("res", 285, 670, 590, 130, "Same 2B model, before vs after Adaption\nWrong numbers: 20.1 -> 0.7 per 100 answers\nNumbers correct: 78.5% -> 93.3% (GLM-5.2: 92.8%)", 22, "#fff3bf", OR, sw=3)
text("foot", 360, 815, "465 held-out questions on real Odisha notices", 18, "#57534e")
doc = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": els,
       "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}
json.dump(doc, open("posts/patra_architecture.excalidraw", "w", encoding="utf-8"), indent=1)
print(len(els), "elements")
