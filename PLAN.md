# Patra (ପତ୍ର): LOCKED 23 Nov 2026

**One line:** a small open model that reads a government notice it has never seen, answers in Odia, keeps every number exact, and says "this is not in the document" instead of guessing.

**Pitch:** big general models invent numbers in low-resource languages, and fact-memorising assistants go stale the day a new notice comes out. Patra stays faithful to *today's* document. Odia is the hardest test; Hindi and English are the controls.

## Why this wins with Adaption's panel
- Researcher panel → rigour: public tests plus our own, error bars over 3 seeds, frontier baseline, cost per 1k answers, ablations.
- Team themes: small beats big, reach (under-served language), data quality, keeping up as the world changes.
- Platform depth: Forge (real PDFs) → Expand (register/coverage) → hallucination_mitigation + safety_categories → preference_pairs → **SFT → DPO** (no public precedent) → custom_evals.
- Different from Sahayak Bangla (closed-book, 20 schemes) and HelaLM/Diyo (general assistants).

## Headline number
**Number errors per 100 answers on notices issued after the training data**, comparing:
base 4B · base 4B with the document in the prompt · frontier API (deepseek-v4-flash / gemma-4-31b via Adaption) · Patra-SFT · Patra-DPO.
Also: abstention precision/recall, over-refusal rate, answer correctness (2 native annotators, Cohen's kappa), cost per 1k, CPU latency.
Not-worse checks: IndicGenBench XQuAD-IN (or), Flores en→or, MILU-Odia.

## Data
1. **Real Odia documents:** Odisha government department notices, circulars and scheme guidelines; Odisha Gazette; PIB Bhubaneswar Odia releases. Unicode where possible; legacy fonts converted (release the converter).
2. **Split by date:** train on documents up to a cutoff; test set = ~300 questions from documents after the cutoff.
3. **Q&A rows:** (document excerpt, question) → answer quoting exact numbers, or "ଏହି ତଥ୍ୟ ଦସ୍ତାବିଜରେ ନାହିଁ" (this is not in the document). Include unanswerable questions (~25%).
4. **Preference pairs:** chosen = exact numbers / honest abstention; rejected = altered number, invented fact, or false refusal. 12k pairs for DPO.
5. **Number rule in code:** normalise Odia digits (୦–୯) ↔ ASCII; every number in an answer must appear in the source, or the answer is flagged.

## Base model
Qwen3.5-4B first (strong multilingual, the Sahayak precedent for comparison), gemma-3-4b as the ablation. Must run quantised on a CPU laptop.

## Credits (2,048 left after the pilot)
| Week | Work | Budget |
|---|---|---|
| W1 (to 28 Nov) | Forge on PDFs, adapt + Expand, first SFT run | ~500 |
| W2 (29 Nov–5 Dec) | 12k preference pairs, DPO, 3 seeds | ~700 |
| W3 (6–12 Dec) | Ablations (Forge-only / +Expand / +DPO), Hindi/English control, final | ~600 |
| Reserve | Stalls and reruns | ~250 |
Rules: `estimate=True` before every job; pilot at small size; cancel any job stuck >30 min with 0 progress; at most 5 concurrent fine-tunes.

## Timeline
- 23–25 Nov: collect PDFs, font converter, date split, seed Q&A. (KaneCLI is due 26 Nov, so it comes first on 24–26.)
- 26–28 Nov: Adaption data jobs + SFT run 1 → Week 1 LinkedIn post.
- 29 Nov–5 Dec: annotators label the test set; DPO; evaluation harness on Kaggle T4 → Week 2 post.
- 6–12 Dec: ablations, controls, CPU demo, model card → Week 3 post.
- 10–17 Dec: release on HF + Kaggle, write-up, submit by 16 Dec (one day of buffer).

## People
- User: spoken-Odia listening check, reads Hindi and Telugu.
- 2 native Odia readers: label ~300 test questions (to be recruited by 29 Nov).
