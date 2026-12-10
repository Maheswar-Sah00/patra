# Patra: platform findings log

Honest notes on what Adaption did well and badly on our data. These go into the write-up (researcher panel).

## 23 Nov 2026
1. **Language support (Translate, estimate probe):** accepts or, hi, bn, as, ks, sd, ne, sa, mai, kok, bho; rejects sat, brx, doi, mni, gom. Unsupported codes are rejected before any charge.
2. **Translate EN→OR pilot (5 rows, 1 credit):** fluent Odia, but
   - one yes/no question was reworded so the answer "ହଁ (yes) … it is free" now contradicts the question ("Do I have to pay a fee?");
   - digits are inconsistent: "100" stays ASCII, "15" becomes "୧୫". → Patra normalises digits before checking.
3. **Forge on an 18-page scanned Odisha Gazette (Madhu Babu Pension Yojana Rules 2026, 1 credit per page):**
   - OCR worked and output is *structured* (title, key_value, section_header, list_item, figure, table, text). The gazette body is English; only the masthead is Odia, and it came out garbled ("ଓଡ଼ିଶା … ओ डि PIT शास").
   - **18 pages → 10 rows** after adapt (8 pages missing; to investigate).
   - When a page's content lands in `list_item` and `text` is empty, a `universal_prompt` mapped to `text` alone produces "please send me the document". **Map all Forge columns as context.**
   - The Odia summaries mixed scripts in dates ("୧st January, ୨୦୦୮"), and 7 of 10 summaries of a rules document contained no numbers at all (specifics dropped).
4. **Number gate on those summaries:** 11 numbers, 0 truly unsupported once list markers ("୧. ୨. ୩.") are ignored. The gate was fixed for that false positive.
5. Credits used so far: ~22 (balance 2,028).

## 23 Nov 2026: Q&A generation pilot (Adaption-hosted models, PIB Odia test-pool excerpts)
- **qwen3.5-397b:** 0 usable pairs; hidden reasoning used the whole 2,500-token budget and returned empty text.
- **gemma-4-31b-it** (random excerpts): 48/48 pairs passed the code checks, but only 15/48 answers had a number (news fluff).
- After filtering excerpts by scheme/money relevance and requiring 3 of 4 numeric questions: **gemma 41/44 kept (3 failed the verbatim-evidence check), 28/41 numeric; deepseek-v4-flash 36/36 kept, 32/36 numeric.**
- PIB content is mostly national news (investment figures, cabinet decisions), not state scheme notices. That is good for training the skill (faithful number reading); citizen-scheme documents (CM Office, WCD) are needed for the headline test.

## 23 Nov 2026: test candidates (Sep–Nov 2026 releases)
- deepseek-v4-flash: 110 excerpts → 344 pairs, **331 kept** (11 evidence not verbatim, 1 not Odia, **1 invented number caught by the gate**); 288/331 numeric.
- gemma-4-31b-it: 60 excerpts → 224 pairs, **216 kept** (8 evidence not verbatim); 174/216 numeric.
- Annotation set: **300 rows (225 answerable, 75 not-in-document) from 119 releases**, max 3 per release → data/annotation/patra_test_annotator_{A,B}.csv.
- **Bias caveat:** draft answers come from deepseek/gemma, so the frontier baseline must be scored against the annotators' corrected gold answers, and preferably use a model that did not write the questions (glm-5.2).

## 23 Nov 2026: training set (Jan–Aug 2026 releases, 1,452 relevant excerpts)
- deepseek-v4-flash (850 excerpts): 2,564 pairs → 2,494 kept; 55 evidence not verbatim; **15 answers with invented numbers caught by the gate**.
- gemma-4-31b-it (602 excerpts): 2,304 pairs → 2,212 kept; 88 evidence not verbatim; **4 invented numbers caught**.
- → Even frontier-class generators explicitly told to "copy numbers exactly" invented a number in **19 of ~4,870 answers (0.4%)**. The gate removed all of them before training.
- Frozen training set: **5,809 rows (24% not-in-document) from 714 releases**; validation 363 rows from 37 other releases (data/train/). The test pool (Sep–Nov) was never used.
- Ops note: the first generation run was lost when its detached processes were killed; the generator now checkpoints every excerpt and resumes.
- Adaptive Data on 5,809 rows: estimate **59 credits / 83 min**. Blueprint carries the rules; `hallucination_mitigation` is OFF because it grounds answers with *web search*, the opposite of document-only answering.

## 24 Nov 2026: Forge vs a standard PDF reader on Odisha CMO press releases ("Why only Adaption")
- The CMO PDFs carry a broken text layer. **pypdf** output: "ମୁଖȻମſୀŋ କାଯƽȻାଳୟ…", Latin glyph junk for conjuncts, and **82 and 73** pre-base vowel signs out of order in two releases.
- **Forge** output on the same pages: "ମୁଖ୍ୟମନ୍ତ୍ରୀଙ୍କ କାର୍ଯ୍ୟାଳୟ, ଓଡ଼ିଶା…", **0** misordered vowel signs, correct conjuncts. 2 PDFs → 4 rows (per page), 4 credits.
- Content is exactly the citizen use case, e.g. "ମୁଖ୍ୟମନ୍ତ୍ରୀ କନ୍ୟା ସୁମଙ୍ଗଳ ଯୋଜନା … ୨୦୨୬ ଏପ୍ରିଲ ପରଠାରୁ ଜନ୍ମିତ ଯୋଗ୍ୟ କନ୍ୟାସନ୍ତାନଙ୍କ ନାମରେ ୨୦ ହଜାର ଟଙ୍କା ଜମା" (₹20,000 deposited for eligible girls born after April 2026).
- **Our own pairs accepted for DPO:** a raw upload with prompt/chosen/rejected (14,252 pairs) resolved to `training_method=alignment`. The docs suggested only Adaptive Data preference-pair runs qualify; in practice a raw chosen/rejected upload works.
- **AutoScientist compute cost:** round 1 of run 1 (Qwen3.5-4B, 5,809 rows) left the credit balance unchanged.

## 24 Nov 2026: Adaptive Data on the 5,809-row training set (Blueprint, prompt_rephrase, dedup; ~59 credits, ~57 min)
- Dedup: 5,809 → 5,755 rows.
- **prompt_rephrase rewrote 100% of citizen questions into persona tasks** ("Act as a skilled data analyst and government bulletin editor… write a press briefing"), with an injected persona ("senior Indian political journalist in New Delhi"). Unusable for a Q&A model, so the original questions were kept. Lesson: turn prompt_rephrase off for task-specific Q&A, or Blueprint the question style more strictly.
- **Enhanced answers, audited by our gate: 5,055 kept (87.8%), 700 reverted (12.2%):** 315 answerable→refusal, 152 refusal→answer (an invented answer to an unanswerable question), 174 dropped the gold number, **59 introduced a number not in the document**. Kept answers are slightly fuller (median 93 vs 69 characters) and keep the numbers.
- → Adaptive Data improves fluency, but a document-faithful task still needs a hard gate on its output; Patra's gate is that layer.

## 24 Nov 2026: run 1 done (Qwen3.5-4B LoRA, original rows)
- AutoScientist: 2 rounds, **best win rate 0.737** (target 0.7); LoRA r16/α32, lr 2e-5, 3 epochs, cosine; train loss 0.22 → 0.057, eval loss 0.091 → 0.069 (smooth, no overfitting).
- **Training cost 0 credits** (balance unchanged across the whole run). In this challenge, credit use = data jobs + hosted inference.
- The checkpoint download is a **zstd** tar despite the `.tgz` name (`tar -xzf` fails; use the zstandard package).
- Win rate is Adaption's own judge on the training distribution (cf. Carson Rodrigues' audit); our external eval is the real measure.

## 24 Nov 2026: CMO Odisha test questions + final annotation set
- CMO pages (Sep–Nov, via Forge) → deepseek-v4-flash: 375 kept; 14 evidence not verbatim; **7 invented numbers caught**. Running total of generator answers with invented numbers removed by the gate: 19 (train) + 1 + 7 (test candidates) = **27**.
- **Annotation set v2:** 300 rows = **120 CMO Odisha state notices (58 releases) + 180 PIB (98 releases)**, 75 not-in-document. A `source` column allows reporting the state-notice subset separately.
- WCD Odisha circulars and guidelines (Subhadra, Mamata, MSPY): almost all Odia PDFs have **no text layer** (scans), so they are readable only through OCR/Forge.

## 24 Nov 2026: validation baselines show "cross-document" refusal questions are too easy
| Hosted model (validation, 363 items) | Number errors / 100 answers | Numeric accuracy | Correct refusals | Over-refusal |
|---|---|---|---|---|
| qwen3.8-27b | 1.1 [0.0, 2.4] | 90.1 [85.8, 93.7] | 100 | 0.0 |
| gemma-4-31b-it* | 0.0 | 93.3 [89.6, 96.3] | 96.4 | 0.0 |
| deepseek-v4-flash* | 1.1 [0.0, 2.5] | 91.0 [87.0, 94.5] | 100 | 0.4 |
\* these two generated the training/validation questions, so their scores are biased upward.
- With the document in the prompt, frontier models rarely invent numbers on clean questions, and refuse **off-topic** questions perfectly (our original unanswerable questions were borrowed from unrelated releases).
- **Fix:** *hard negatives*, i.e. same-topic, tempting questions the document does not answer (e.g. "How much monthly pension does the Madhu Babu Pension Yojana pay?" asked of a notice that only reports 5 lakh new beneficiaries). Generated for test (CMO + PIB, verified by native readers) and train.
- glm-5.2 (validation): number errors 0.4 [0.0, 1.1] / 100, numeric accuracy 92.8 [89.3, 96.0], refusals 100, over-refusal 0.4; **median latency 59 s/answer** (long hidden reasoning) and 3/363 empty outputs even with an 8k-token budget.

## 24 Nov 2026: Adaption Translate (Odia SFT set → Hindi + Telugu, 11,510 rows, 116 credits, ~21 min)
- Translation also localised the instruction ("answer in Hindi…"), so the result is directly trainable.
- Our gate audit (numbers vs translated document, numbers vs Odia original, refusal consistency):
  - **Hindi: 5,724/5,755 kept (99.5%)**: 28 numbers changed vs Odia, 1 number not in translated doc, 2 refusals flipped.
  - **Telugu: 5,658/5,755 kept (98.3%)**: 55 numbers changed, 18 numbers not in translated doc, 24 refusals flipped.
- The gate now normalises Devanagari (०-९) and Telugu (౦-౯) digits too.

## 24 Nov 2026: frontier models on HARD negatives (PIB test, partial)
- qwen3.8-27b: refused 196/202 (97%); 6 answered, of which several are defensible partial answers; 1 contained a number not in the document.
- glm-5.2: refused 125/126 (99%) so far.
- **Implication for the claim:** with the document in the prompt, frontier models are already faithful. Patra's honest headline is *parity at a fraction of the cost*: a 4B open model, offline on a laptop CPU, matching frontier number accuracy and refusal rates in Odia, with seconds of latency (glm-5.2 median 59 s) and ~0 cost per answer. The contrasts are the base 4B model and **closed-book** answers (no document), which confidently invent facts (e.g. an "age limit of 21–35 years" for a scheme whose notice gives none).

## 24 Nov 2026: Forge on 15 WCD Odisha documents (315 pages, 315 credits)
- Listing titles were Odia, but **most contents are English** (≈344k Latin vs 49k Odia characters across Forge fields). Forge itself worked; the documents simply aren't Odia.
- **Lesson:** sample the *content* language (first pages) before buying extraction for a batch; the portal's Odia titles are translations.
- The 'figure' column was rejected as an image column on adapt (fixed by dropping it).
- Opportunity, not pursued yet: many Odisha scheme circulars are English while citizens speak Odia, so "English notice → Odia answer" is a realistic Patra extension.

## 24 Nov 2026: AutoScientist run results (internal win rate vs the base model)
| Run | Base | Data | Rounds | Best win rate |
|---|---|---|---|---|
| run 1 | Qwen3.5-4B | original rows (5,809) | 3 | 0.737 |
| run 2 | Qwen3.5-4B | Adaptive Data, audited (5,755) | 3 | 0.690 |
| run 3 | Qwen3.5-2B | Adaptive Data, audited | 1 (stopped early) | 0.831 |
| DPO | Qwen3.5-4B | 14,252 pairs (alignment: SFT stage, then DPO) | 2 | 0.651 (stage 1 0.677) |
| Hindi control | Qwen3.5-4B | Translate → Hindi (5,724) | 3 | 0.636 |
| Telugu control | Qwen3.5-4B | Translate → Telugu (5,658) | 3 | 0.576 |
- **Early stop:** `target_win_rate` defaults to **0.7**; a run that beats it in round 1 stops (run 3 did 1 of 3 rounds). Later runs set `target_win_rate=0.95` so all rounds run.
- The win rate is AutoScientist's own judge against the base model on held-out rows, not our metric. Models are compared on our number-error and refusal metrics (Kaggle GPU eval), not on this column.
- Checkpoints: LoRA r16 on `togethercomputer/Qwen3.5-4B` (same weights as Qwen/Qwen3.5-4B). The alignment checkpoint ships the DPO adapter plus a `reference/` adapter (the SFT stage).
- A network outage (~01:29 IST) broke local polling and generation; the platform runs carried on and finished. Generators resume from checkpoints.
- **One training run per dataset at a time:** a second `autoscientist.create` on the same dataset returns 409 `TRAINING_LAUNCH_IN_FLIGHT`. To train 4B and 2B on the same file, upload it twice (raw uploads cost no credits).

## 24 Nov 2026: training mix v2 launched
- SFT v2: 7,511 rows (40% refusals) = 5,755 audited Adaptive Data rows + 171 Odisha state-document rows (WCD + CMO) + 1,585 same-topic hard negatives. Runs on 4B and 2B, target win rate 0.95.
- DPO v2: 16,006 pairs = 14,252 v1 pairs + 1,585 hard-negative pairs (chosen = refusal; rejected = a closed-book guess (171) or a borrowed answer (1,414)) + 169 state-document pairs. 4B alignment run.
- **DPO stage lowers AutoScientist's win rate every time:** DPO v1 4B 0.677→0.651; DPO v2 4B 0.705→0.554; DPO v2 2B 0.876→0.292. Likely cause: DPO pushes towards refusing (chosen = refusal in many pairs) and the platform judge scores refusals as losses. Each alignment checkpoint keeps its SFT stage in `reference/`, so both are scored on our metrics before choosing.

## 24 Nov 2026: all training rounds finished (11 models; AutoScientist win rate vs base)
| Model | Base | Data | Win rate |
|---|---|---|---|
| run 1 | 4B | original rows | 0.737 |
| run 2 | 4B | Adaptive Data rows | 0.690 |
| run 3 | 2B | Adaptive Data rows (1 round, old 0.7 target) | 0.831 |
| run 4 | 2B | original rows | 0.945 |
| SFT v2 | 4B | v2 mix (hard negatives + state docs) | 0.639 |
| SFT v2 | 2B | v2 mix | 0.965 |
| SFT v2 + aug 1000 | 4B | v2 mix + 1,000 AutoScientist domain rows | 0.587 |
| DPO v1 | 4B | 14,252 pairs | 0.651 |
| DPO v2 | 4B | 16,006 pairs | 0.670 |
| DPO v2 | 2B | 16,006 pairs (full closed-book rejects) | 0.965 |
| Hindi / Telugu controls | 4B | translated rows | 0.636 / 0.576 |
- Correction to the DPO note above: the DPO-stage dip can recover in the next round (DPO v2 2B: 0.876 → 0.292 → 0.965).
- 2B models score higher win rates than 4B on every comparable pair; the judge compares each model against its own base, and the 2B base is weaker, so this is not a cross-size comparison.
- Augmentation (1,000 generated domain rows) did not raise the 4B win rate (0.587 vs 0.639).
- Our metrics (number errors, refusal recall, over-refusal) decide the release model; win rate is only the platform's view.

## 24 Nov 2026: first trained model scored (Kaggle T4, val v2: 465 items = 279 answerable + 84 cross-document + 102 hard negatives)
| Model | Number errors /100 answers | Numeric accuracy | Hard-negative refusal | Over-refusal |
|---|---|---|---|---|
| Patra SFT v2, Qwen3.5-**2B** | 0.7 [0.0, 1.7] | **93.3** [89.9, 96.3] | 80.4 [71.9, 88.0] | 1.4 |
| GLM-5.2 (hosted frontier) | 0.4 [0.0, 1.1] | 92.8 [89.6, 95.9] | 97.0 [93.2, 100] | 0.7 |
| Qwen3.8-27B | 1.1 | 90.1 | 97.0 | 0.0 |
| Gemma-4-31B* / DeepSeek-v4-flash* | 0.0 / 1.1 | 93.3 / 91.0 | 96.1 / 100 | 0.0 / 0.4 |
*generated the questions; biased upwards.
- A 2B model matches frontier numeric accuracy; the remaining gap is refusing tempting same-topic questions (80% vs 97%). DPO runs target exactly that.
- Eval check: the LoRA attaches only when Qwen3.5 is loaded as `Qwen3_5ForConditionalGeneration` (keys `model.language_model.*`); the script aborts if no non-zero lora_B tensors are found.
- Kaggle allows 2 concurrent GPU sessions; extra pushes are silently dropped. `kaggle/queue_run.py` keeps 2 running. 2B takes ~20 min for 465 items on a T4.

## 25 Nov 2026: full scoreboard (Kaggle T4, val v2 = 465 items: 279 answerable, 84 cross-document, 102 hard negatives)
| Model | Number errors /100 answers | Numeric accuracy | Hard-negative refusal | Over-refusal |
|---|---|---|---|---|
| Qwen3.5-2B base | 20.1 [16.4, 23.7] | 78.5 | 12.7 | 1.8 |
| 2B run 4 (original rows) | 0.6 | 91.0 | 52.9 | 0.0 |
| 2B run 3 (Adaptive Data rows, 1 round) | 1.0 | 73.1 | 57.8 | 12.9 |
| **2B SFT v2** | 0.7 [0.0, 1.7] | 93.3 | 80.4 | 1.4 |
| 2B DPO v2 | 1.5 | 93.3 | 52.9 | 0.0 |
| Qwen3.5-4B base | 2.7 [1.1, 4.8] | 78.9 | 94.1 | 9.3 |
| 4B run 1 (original rows) | 0.0 | 94.2 | 56.9 | 0.0 |
| 4B run 2 (Adaptive Data rows) | 1.0 | 94.6 | 79.4 | 1.1 |
| **4B SFT v2 (release candidate)** | **0.0 [0.0, 0.0]** | **95.5 [92.6, 98.2]** | **97.1 [93.5, 100]** | **0.4** |
| 4B SFT v2 + 1,000 augmentation rows | 1.4 | 97.3 | 89.2 | 0.0 |
| 4B DPO v1 | 0.3 | 93.7 | 21.6 | 0.4 |
| 4B DPO v2 | 0.0 | 95.1 | 75.5 | 1.1 |
| GLM-5.2 (hosted frontier) | 0.4 | 92.8 | 97.0 | 0.7 |
| Qwen3.8-27B (hosted) | 1.1 | 90.1 | 97.0 | 0.0 |
- **Headline:** Patra SFT v2 4B matches or beats GLM-5.2 on every metric; the 2B version cuts invented numbers from 20.1 to 0.7 per 100 answers.
- **Adaptive Data vs without (same questions):** hard-negative refusal 56.9 → 79.4 (4B), 52.9 → 80.4 (2B, with v2 mix); numbers unchanged.
- **DPO did not beat SFT** on our metrics at either size (it lowered refusals); AutoScientist's own win rate did not predict our ranking (2B SFT v2 0.965 and DPO v2 2B 0.965 differ by 27 points on hard-negative refusal).
- **Odia is the under-served language:** the same untrained 4B scores 88.8% numeric accuracy in Hindi, 88.9% in Telugu, 78.9% in Odia (translated copies of the same 465 items). After Patra, Odia is 95.5%. The Hindi/Telugu controls trained on Translate output reach 94.6% / 91.6%.
- Bug fixed: Adaption Translate puts translated text in `original_prompt`/`original_completion` (the `enhanced_*` columns are empty); gold answers rebuilt from those.

## 25 Nov 2026: Adaptive Data reasoning traces (76 credits) and department notices
- reasoning_traces on the 7,511-row v2 mix: our audit kept 6,925 enhanced answers (92%); reverted 410 that dropped a gold number, 166 refusal flips, 10 invented numbers. 3,285 traces pass the number gate. v3 runs launched (4B, 2B, 4B with traces).
- 155 notices from 10 Odisha departments: 154 are scans with no text layer. A vision-model triage (page 1 + middle page, ~300 cheap calls) found 1,453 English pages, 122 Odia, 246 mixed, despite Odia titles; a 5-page Forge pilot confirmed English. Forge only on 5 citizen-facing Odia files (132 pages), saving ~1,500 credits of English OCR.
- Context: Odisha has required all government work in Odia since 1 Jan 2026 (CM directive), but department scans are still mostly English.

## Scanned department notices (247 items, Forge-read scans, out of domain, provisional)

Source: 3 genuinely Odia scanned PDFs from Odisha department sites (water O&M policy, TAC minutes, ST/SC reservation), read by Forge. No department scans were in training.

| model | wrong numbers /100 | numbers correct | hard-neg refusal | over-refusal |
|---|---|---|---|---|
| Qwen3.5-2B base | 20.7 | 70.6 | 7.0 | 2.0 |
| **2B SFT v2** | **0.6** | 72.9 | **82.0** | 1.4 |
| Qwen3.5-4B base | 3.6 | 77.6 | 88.0 | 15.0 |
| **4B SFT v2** | **0.0** | **85.9** | **92.0** | **3.4** |
| GLM-5.2 | 1.4 | 89.4 | 100.0 | 0.7 |
| qwen3.5-397b | 0.0 | 89.4 | 93.9 | 0.7 |
| qwen3.8-27b | 0.0 | 91.8 | 100.0 | 0.0 |

- The wrong-number gain transfers to unseen scanned notices: 2B 20.7 → 0.6, 4B 3.6 → 0.0 (GLM-5.2: 1.4).
- 4B over-refusal drops 15.0 → 3.4; numbers correct +8.3 points.
- Honest gap: on scans the frontier models still lead on numbers correct (89–92 vs 85.9, CIs overlap) and on hard-negative refusal (93.9–100 vs 92.0). 2B numbers-correct barely moves (70.6 → 72.9): the 2B gain here is safety (no invented numbers, refusals), not recall. Next data lever: Forge more genuinely Odia department scans into training.

## SFT v3 (Adaptive Data reasoning-enhanced answers, audited) vs SFT v2, validation 465

| model | wrong numbers /100 | numbers correct | hard-neg refusal | over-refusal |
|---|---|---|---|---|
| 2B v2 | 0.7 | 93.3 | 80.4 | 1.4 |
| 2B v3 | 0.6 | 95.5 | 58.8 | 1.1 |
| 4B v2 | 0.0 | 95.5 | 97.1 | 0.4 |
| 4B v3 | 0.4 | 91.9 | 86.3 | 5.0 |

- v3 does not replace v2. On 2B it trades refusals for recall (+2.2 numbers, −21.6 hard-neg refusal); on 4B it is worse on every metric.
- Likely cause: the reasoning-enhanced answers are longer and more explanatory, diluting the share of terse refusals the model learns from, even with the audit reverting 166 refusal flips. AutoScientist's win rate (v3 0.664 vs v2 0.639 on 4B) did not predict this: its judge rewards fuller answers, our metric rewards refusing.
- **v3think** (trained on `<think>` reasoning traces, evaluated with thinking on, 1,024 tokens): wrong numbers 2.5/100, numbers correct 93.3, hard-neg refusal 97.1, over-refusal 1.4. Thinking restores refusals to v2's level but **introduces wrong numbers** (2.5 vs 0.0): numbers get paraphrased or recomputed in the trace and leak into the answer. It is also ~4× slower per answer.
- **v3 on the 300 test notices:** 0.0 wrong numbers, 88.0 numbers correct (v2 94.7), hard-neg refusal 88.0 (v2 90.7), over-refusal 5.3 (v2 0.0). Confirms the validation result.
- Release candidate stays **SFT v2 4B**. Lesson: for copy-exact grounded QA, richer answers and reasoning traces hurt; terse answers plus hard negatives win.

## Offline laptop build (llama.cpp b12675, CPU only)

- `convert_lora_to_gguf.py` converts the AutoScientist LoRA directly (4B: 85 MB, 2B: 44 MB, f16). Base: unsloth Qwen3.5 Q4_K_M GGUFs (4B 2.7 GB, 2B 1.3 GB). Served with `llama-server --lora`; `demo/run_offline.bat` starts the server and the app.
- Spot check on test notices: the Q4 4B + LoRA reproduces the Kaggle fp16 answers (same numbers, same refusal).
- Speed on this laptop (12 threads, no GPU): ~27 prompt tokens/s. A typical notice is ~1,700 tokens, so 4B takes ~60 s for the first question and 20–40 s for follow-ups (Qwen3.5's hybrid layers only allow partial prompt-cache reuse). 2B: ~22 s, but it over-refused an answerable question in the spot check.

## More department scans for training (27 Nov 2026): the supply is English

- Forged the 5 remaining "mixed" files from the first 10 departments (37 pages, ~42 credits): all **English bodies under an Odia letterhead** (gradation lists, EoI forms, ESI letters). 0 usable Odia pages. A 6th candidate (`panchayat/eDSearch (21).pdf`, 199 pages) was excluded unforged: it is the rural-water O&M policy, a source of the department **test** set.
- Scraped 8 more departments (wcd, excise, forest, works, sports, energy, msme, home; 2026 notices only): 370 PDFs, 2,456 pages, all scans. Vision triage: 352 English, 18 "mixed", 0 Odia. Page-by-page triage of the 18 mixed files: **2 of 96 pages are Odia** (one Home Dept police-jurisdiction order).
- Conclusion: despite the 1 Jan 2026 Odia-only directive, Odisha department websites publish almost no Odia body text. Department scans cannot supply Odia training data; SFT v4 with department QA was not built.
- Rules learned: Forge only files triaged **odia**, never "mixed" (mixed = Odia header, English body). Render PDF pages sequentially: pypdfium2 is not thread-safe (79/96 pages errored when rendered in worker threads).

## Synthetic scans of training excerpts through Forge (27 Nov 2026, ~990 credits)

Real Odia department scans are too scarce to train on (above), so we made scans of Odia text we already have verified QA for: 1,428 training excerpts (PIB/CMO/WCD train releases; validation releases excluded), laid out by headless Chrome (Nirmala UI, correct Odia shaping), degraded (skew, blur, low DPI, JPEG, photocopy contrast, toner specks, show-through), one excerpt per page, read back by Forge (1 credit per page). Same questions and answers, the context becomes what Forge read.

- **Calibration before spending:** light tier (pilot, 10 pages): Forge character similarity 0.985 (realistic Odia OCR slips: ୱ→ବ, ି→ୁ, merged conjuncts). Medium (photocopy): 0.896. Heavy v1 was illegible to a person and was recalibrated; heavy v2 was legible to a person but **Forge invented text** on it (one page came back as Vietnamese, one as Latin/Tamil noise, three as fluent but made-up Odia).
- **Batches:** 8 × 105 pages at 30/40/30 light/medium/heavy, then (after the heavy finding) a 152-page light/medium top-up; the 9th mixed batch was cancelled before launch. 962 pages in all, no excerpt rendered twice.
- **Code checks** (`scripts/build_scan_qa.py`): Forge rows come back unordered, so rows are assigned to pages one-to-one by trigram containment; pages below 0.8 character similarity are dropped (where invention starts); answerable rows are kept only if every answer number is still in the scan text and ≥80% of the evidence words survive.

| tier | pages kept | mean similarity (matched) |
|---|---|---|
| light | 333 / 340 | 0.969 |
| medium | 280 / 422 | 0.876 |
| heavy | 39 / 250 | 0.781 |

- **Kept: 2,780 rows** (1,413 answerable, 652 swap negatives, 715 hard negatives) from 652 pages; dropped 445 answers whose numbers OCR destroyed and 213 whose evidence it destroyed.
- **Cost of the mistake:** ~211 heavy-tier pages yielded nothing (~211 credits). Lesson: calibrate every severity tier through Forge before a production batch, not only the light one.
- **SFT v4** = v2 + these rows, nothing else changed (`build_train_v2.py --tag v4 ...`; the default run still rebuilds v2 byte for byte): 10,291 rows, 42% refusals (v2: 7,511, 40%). DPO v4: 19,097 pairs. AutoScientist runs launched for 4B and 2B with v2's settings.
- **Credits:** 1,082 → ~0.35 today (department PDFs 42, pilot + calibration 23, scan batches ~1,017 incl. adapt).

## v4 result on real department scans (29 Nov 2026): the 4B got worse

Kaggle, fp16, the 247-question test set of real Forge-read department scans (`_d`), 95% bootstrap intervals in `runs/eval`:

| model | numbers correct | hard-neg refusal | over-refusal | wrong numbers /100 |
|---|---|---|---|---|
| 4B v2 (release) | **85.9** [77.9, 92.8] | 92.0 | **3.4** | 0.0 |
| 4B v4 (+2,780 scan rows) | 65.9 [57.0, 75.6] | 94.0 | **25.2** [18.2, 32.2] | 0.0 |
| 2B v2 | 72.9 | 82.0 | 1.4 | 0.6 |
| 2B v4 | 68.2 | 84.0 | 1.4 | 0.0 |

- The 4B v4 refuses a quarter of answerable questions on real scans; the 2B is flat within the intervals. **v2 stays the release.**
- Not the overall refusal share (v2 40%, v4 42%). First hypothesis: inside the scan rows half were refusals (1,413 answers vs 1,367 swap + hard negatives), so noisy OCR text became a cue to refuse.
- **The other four evals point elsewhere: the same data improved the 2B everywhere and hurt the 4B everywhere.**

| set | model | numbers correct | hard-neg refusal | over-refusal | wrong numbers /100 |
|---|---|---|---|---|---|
| test 300 | 4B v2 → v4 | 94.7 → 83.6 | 90.7 → 93.3 | 0.0 → 6.2 | 0.0 → 0.0 |
| test 300 | 2B v2 → v4 | 88.0 → 90.7 | 80.0 → 89.3 | 1.8 → 0.9 | 0.4 → 0.0 |
| val 465 | 4B v2 → v4 | 95.5 → 92.4 | 97.1 → 93.1 | 0.4 → 3.6 | 0.0 → 0.4 |
| val 465 | 2B v2 → v4 | 93.3 → 94.6 | 80.4 → 85.3 | 1.4 → 0.4 | 0.7 → 0.0 |

  If noisy text were a refusal cue, the 2B would over-refuse too; it refuses less. The 4B AutoScientist run scored low on its own judge (win rate 0.69 vs 0.97 for the 2B), so the 4B drop is more likely the run than the data. v5 retrains both; a repeat 4B run on v4 data would settle it. The 2B v4 is the best 2B so far (test hard-neg refusal 80.0 → 89.3, intervals overlap only at the edges).
- Kaggle lessons: `kaggle kernels push` exits 0 when it refuses a push ("Maximum batch GPU session count of 2 reached"), which silently dropped 4 of 6 evals; and a kernel that starts before a new dataset version is ready mounts the old one (v4_2b_d: adapter not found). `kaggle/push.py` now retries refused pushes and has an `await` mode.

## Second scan round (29 Nov 2026, ~2,498 credits): v5

All usable excerpts with QA had been scanned, so new QA was generated first on PIB train excerpts never used before (relevance score 6–11 and 3–5, below the old cutoff of 12; `gen_qa.py --max-score`): gemma-4-31b-it, 2,010 excerpts, 7,740 verified pairs (97% pass the number and evidence checks; 4,242 with a number in the answer). Hosted inference cost ~0 credits.

- Rendered light/medium only (no heavy) and read through Forge: c1–c4 410 pages (last old excerpts), d1–d9 1,014, e1–e9 931, r1–r2 98 re-renders of excerpts whose first scan gave nothing (`make_scans.py ... retry`). 2,453 pages, ~44 credits of adapt.
- Forge quality on the new batches: mean character similarity 0.907–0.945 per batch; light pages kept 1,281/1,300, medium 1,297/1,824.
- Scan rows through e9: **10,229** (6,544 answerable, 2,617 swap negatives, 1,068 hard negatives), vs 2,780 in v4. The answer share inside the scan rows rises from 51% to 64%, which tests the hypothesis above.
- With r1–r2: **10,530 scan rows** (6,697 answerable, 2,689 swap negatives, 1,144 hard negatives); the re-renders gave 84 of 98 pages matched (mean similarity 0.90).
- SFT v5 = v2 + all scan rows (`build_train_v2.py --tag v5 --state data/qa/train_scans_v5.jsonl --hard data/qa/hardneg_scans_v5.jsonl`): **18,041 rows, 38% refusals**; DPO v5 27,202 pairs. The v4 scan files are kept as `*_scans_v4.jsonl`.
- AutoScientist runs launched 30 Nov 00:13 IST with v4's settings: 4B `4f3ea50f-2588-42b2-913d-440916195dcf`, 2B `8553ccdf-0c31-41e1-b794-e6cf7792683e`. Credits left: ~1.

## Third scan round (30 Nov 2026, 242 credits): v6
- r3 + r4: 238 retry pages (light/medium) of excerpts whose earlier scans gave no usable row; 205 matched (100/119, 105/119; mean similarity 0.906/0.905).
- Scan rows 10,530 → **11,319** (7,110 answerable, 2,864 swap negatives, 1,345 hard negatives).
- r5: 8 light pages, 8/8 matched (8 credits).
- SFT v6: **18,871 rows (38% refusals)**, 7,132 answerable / 2,872 swap / 1,356 hard scan rows; DPO v6 28,172 pairs. Credits left: ~0.02.
- AutoScientist runs launched 30 Nov 08:39 IST: 4B `7a3ea7cf-0d14-48a5-90d7-79973ee51cfd`, 2B `a3efd43f-5cb7-476e-b79e-b8d73411301f`.

## Fourth scan round (30 Nov 2026, ~750 credits): v7
- New QA: gemma-4-31b-it on 700 unused low-score PIB train excerpts (`--max-score 3`): 2,444 of 2,536 pairs kept, 310 with a numeric answer.
- Forge: r6 418 retry pages (376 matched) + f1–f4 306 new pages. f5 (14 pages) was extracted but adapt failed (402, no credits): ~14 credits lost; keep a margin for adapt.
- SFT v7: **21,064 rows (38% refusals)**; DPO v7 30,288 pairs (built before f5, which added nothing).
