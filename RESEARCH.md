# Adaption × HackCulture: Adaptive Intelligence Challenge, research (23 Nov 2026)

## >>> FINAL SHORTLIST (23 Nov, after 4 research strands + live language probe). Start here.
**Platform facts that shape everything:**
- **Gaps nobody has shown publicly** (GitHub/HF search of ~150 repos): SFT→DPO with `preference_pairs` (needs 12k pairs); `hallucination_mitigation`; `safety_categories`; `custom_evals` (your own judge rubric); Forge documents → model end to end (only AeroMed India); `extend_trajectories` multi-turn; stacks with file_search/MCP/memory. Serving trained LoRAs in a stack is **not documented**.
- **Carson Rodrigues' audit** (zenodo.org/records/23436412): identical runs vary by SD 2.75–3.09, so gaps under ~8 pts are noise. The displayed win rate is measured on the training distribution and disagreed with the held-out score on 44% of run pairs; the held-out score was missing for 31–42% of jobs; Adaption's rewrite broke 8–20% of correct targets, especially "I don't know" answers. **So judges know the platform's own numbers are weak. An entry with honest external evals, multiple seeds and confidence intervals stands out.**
- **Real costs** (Diyo, a likely current competitor building a Nepali offline assistant, github.com/DrSkyle/diyo): Invent 200 rows = 20 credits / 40 min; AutoScientist 2,256 rows, 2 iterations ≈ 360 (may include Invent); 5,820 rows ≈ 62; **two adapt jobs stalled and lost 122 credits**. Invent wrote corrupted Devanagari in 9% of rows. Plan: pilot small, watch every job, cancel stalls.
- **Already won:** HelaLM-4B (Sinhala assistant, Language 1st). Diyo (Nepali) is in this round. A plain "assistant for language X" is crowded, so we win on depth and rigour, not on the language alone.

| # | Idea | Team themes hit | Unshown features used | Public test | Real recurring user | Risk | Score /25* |
|---|---|---|---|---|---|---|---|
| **1** | **Maithili (or Konkani) model that answers citizens' questions *from real government documents*, keeps every number exact, and says "not in this document" instead of guessing** | small-beats-big, under-served language, data quality, tasks a script can't fully check | Forge, hallucination_mitigation, preference_pairs → SFT→DPO, custom_evals, safety_categories | IndicGenBench XQuAD-IN / XorQA-IN / Flores (mai), IndicParam (first small-model score), plus our own held-out set from real PDFs with a native-speaker check | Common Service Centre operators, panchayat and ASHA staff answering scheme questions every day | Translation quality into Maithili unproven (test cheaply first); need 1–2 native speakers | **24** |
| 2 | General Maithili/Konkani assistant (HelaLM pattern) | language, small model | translate, Invent | IndicGenBench, IndicParam | Speakers in general | Looks like a copy of HelaLM; Sarvam-Translate already covers all 22 languages | 19 |
| 3 | Grounded scheme-document QA in Hindi only | small-beats-big, data | Forge, hallucination_mitigation, DPO | XQuAD-IN (hi), own set | Same as #1 | Hindi isn't under-served, so weaker mission fit | 20 |
| 4 | Multi-turn memory assistant (extend_trajectories + stack memory) | continual learning | extend_trajectories, stacks | LongMemEval (their own post already has it) | Vague | No clear user; trained weights can't be served in stacks | 15 |
*Same 5 criteria as their Part 2 rubric: improvement, dataset originality, real impact, AutoScientist depth, release quality.

**Why #1 shows Adaption's true potential:** raw government PDFs (Forge) → Maithili (Expand translate/localize) → pairs where the "good" answer keeps the source numbers and the "bad" one invents them (preference_pairs → DPO, which nobody has shown) → AutoScientist on a 4B base, several seeds → scored on public tests *and* our own judge rubric (custom_evals) → open weights. Headline: "a 4B model, base vs ours vs a frontier API: invented numbers X% → Y%, at Z× lower cost," with confidence intervals.
**CURRENT FIELD (GitHub, 23 Nov):**
- **Sahayak Bangla** (shaon5775, created 21 Nov, Hackyard Dataset Challenge): **our nearest twin.** A Bengali welfare-scheme assistant: 20 hand-checked fact cards from myScheme, rules in code, 1,413 seed rows → Adaption 19,813 → cleaned 6,181 → round 2 5,196; AutoScientist on Gemma-3-4B and Qwen3.5-4B (win rate ~70%); own 290-question test: invented numbers **83% → 2.7%**, yes/no 57% → 98% (via a "rules decide, model explains" router), safety reminder 0.3% → 89%; audit of Adaption output (606 Bangladesh rows, 551 wrong numbers); Kaggle demo. **It is closed-book**: it memorises 20 schemes, so it goes stale when a new notice comes out.
- **CrisisLens** (disaster triage, Qwen3.5-2B): macro-F1 0.715 [CI 0.682–0.743] on 4 unseen disasters vs deepseek-v4-flash 0.606 and gemma-4-31b 0.592; $0 on CPU via llama.cpp; model and data cards, error analysis. **This sets the rigour bar** (CIs, frontier API baselines, cost per 1k, CPU serving).
- **First Wrong Step** (finds the first wrong step in failed agent runs; Who&When Pro; 63 tests; Kaggle T4 scoring).
- **NyayaExtract** (Indian court judgments → JSON; uses a generator for data).
- **Aegis-Sec** (cybersecurity triage dataset, Hackyard).
- **Our positioning vs Sahayak Bangla:** ours is **open-book**. It answers from *any* supplied document, including a notice it has never seen, says "not in this document" otherwise, and is trained on real Odia-script PDFs (legacy font converter) with DPO and external tests. Headline test = documents dated after training.

**LANGUAGE CHOSEN: Odia** (user is a native reader; also knows Telugu and Hindi). 
**Blind panel review (rule 9a, 23 Nov):** E8 Odia gov-doc answerer scored 23/25 as planned, ~18–19 risk-adjusted. Past entries: PolyChart 22, HelaLM 19, Diyo 15, ChartAbstain 14, AeroMed 13, Telugu-120b 9, fraud dataset 8. It does not resemble the failure patterns. Live risks and fixes:
1. **Translationese:** use original Odia-script government PDFs (convert legacy non-Unicode Odia fonts, and release the converter), not PIB translated from English. Use Expand only for register and coverage.
2. **Wrong benchmarks:** the headline metric is **number errors per 100 answers** (base vs base-with-document-in-prompt vs frontier API vs ours, 3 seeds, 95% CI), plus abstention precision/recall and the **over-refusal rate**. IndicGenBench/MILU only show general Odia ability has not dropped.
3. **Clean held-out set:** ~300 Q&A from PDFs dated *after* the training data, 2 native annotators, Cohen's kappa.
4. **Ablations:** Forge-only → +Expand → +DPO, showing what each Adaption stage adds.
5. **Prove the sponsor is needed:** show a frontier API (RAG) getting Odia numbers or abstention wrong, or costing far more per 1k answers.
6. **Order:** ship SFT with the full evaluation first, then DPO. Quantized CPU/offline demo for CSC hardware.
**Before locking (rule 9):** an independent reviewer and a blind gallery test against HelaLM, PolyChart, Diyo and others; a 20-row Maithili translate pilot to check quality; find 1–2 native speakers.

## OFFICIAL RULES (from the full event page screenshot, 23 Nov). These replace section 0 below.
- **Goal:** "Participants will build a **custom model** through Adaption's full adaptive intelligence system, from data to release, with the goal of setting new **state-of-the-art benchmarks** and **releasing weights openly**."
- **Pipeline they expect:** (1) Adaptive Data: Forge (docs → data), Blueprint (tone/safety/policy rules), Expand (242 languages), Invent a Dataset; (2) AutoScientist; (3) Visualize; (4) export and release open weights to **Hugging Face and Kaggle**.
- **Highlights:** individual participation; "Aim for a **measurable performance improvement over a baseline**"; "Publish your model with a **model card, documentation and reproducible results**".
- **Credits:** 1,000 + 250 at sign-up; bonus credits for social media posts and weekly challenges; "**No additional credits will be provided.**" The user has 2,050 to cover everything.
- **Weekly challenges** (most tokens used plus a LinkedIn post tagging Adaption and HackCulture; no project submission needed):
  - W1 23–28 Nov → Logitech MX Keypad
  - W2 29 Nov–5 Dec → Logitech MX Master 4
  - W3 6–12 Dec → Marshall speaker
- **Final submission: 10 Dec 18:00 → 17 Dec 23:59.** Submit the idea description, Kaggle and HF links, the repo and supporting resources. It cannot be modified after submission, and it must align with the theme "Build, Customize & Release".
- **Judging:** 18–19 Dec by **Adaption's judging panel** against "defined judging criteria". The top 10 are announced 19 Dec *with evaluation scores*, and Adaption picks the top 3 "based on its evaluation metrics". Winners are announced 21 Dec.
- **Prizes:** ₹1,50,000 / ₹1,00,000 / ₹50,000 cash, plus a certificate.
- **AMAs:** 3 Dec and 16 Dec, 18:00.
- **Eligibility:** open globally; "aimed at working professionals".
- **Panel frame:** Adaption's research team (Hooker, Roy, Larochelle) scoring on metrics, so the **Academic/technical researchers** frame applies: a public benchmark, an honest baseline, open weights, reproducibility, and an under-served-language mission.

## 0. How the winner is picked (Step 0)
- **Week 1 (22–28 Nov):** "The participant with the most tokens used and a LinkedIn post wins." The poster says "Top credit usage this week plus a LinkedIn post." **No judging panel and no rubric.** Prize: Logitech MX Keypad ($99.99). "One winner every Saturday", so more weeks are likely.
- Sign-up through HackCulture gives **"1000 + 250" credits** (from the event page's own code). The user has 2,050.
- Tag **adaption** and **HackCulture** on LinkedIn.
- Event page: https://hackculture.io/hackathons/adaptive-intelligence-challenge (rendered by JS, so rules beyond the poster could not be read; open it in a browser for the full rules).
- **Same sponsor, same tools, judged by a panel:** the Hackyard *Adaption Dataset Challenge* (16 Nov to 6 Dec 2026, 23:59 IST). Task: "Build an instruction-tuning dataset for an assistant in an underserved language or domain, improve it with Adaption and measure the change." Judged on dataset quality, measurable improvement, relevance of the use case and clarity of the write-up, with an Adaption judge in the final round. Prizes: $100 plus swag, and the top 3 get $1,000 in credits each. https://hackyard.org/events/adaption-labs
- Frame: the usage race needs real heavy jobs (training runs), and Hackyard is a "sponsor states a mission" panel. **One project can serve both.**

## WHAT ONLY ADAPTION CAN DO (23 Nov; their own claims, not independently verified)
| Capability | Their number | What competitors do instead |
|---|---|---|
| **Invent:** dataset from a behaviour description, zero seed data | 19–55% more diverse and ~17% higher quality than Claude Opus 5 / GLM-5.3 generated data; trained model won 54% vs 6x lower for nearest baseline (https://adaptionlabs.ai/blog/measuring-dataset-generation-abilities-with-zero-seed-data) | Others need the schema and seed data first. Frontier APIs' terms restrict training on their outputs; Invent permits it |
| **Expand:** 10 examples → 100k, translate (242 languages), localize | – (https://adaptionlabs.ai/blog/expand) | Bring your own data |
| **Forge:** raw PDFs, scans, handwriting, tables → dataset | "82% quality gains" (https://adaptionlabs.ai/blog/forge) | Custom preprocessing pipelines |
| **Blueprint:** rules become learned penalties in the data | – (https://adaptionlabs.ai/blog/blueprint) | Prompt rules |
| **AutoScientist:** co-optimizes data and recipe | +35% vs their own researchers; win rate 48→64% (https://adaptionlabs.ai/blog/autoscientist); same for 0.8–8B (Tiny AutoScientist) | Together, Predibase, Unsloth: you pick data and hyperparameters |
| **Harness/stack optimization:** small open model beats frontier | Medical long-context 58.1→75.2%, beating frontier models; DeepSeek V4 Flash within 4.9 pts of Opus 5.5 at 15.4x cheaper (https://adaptionlabs.ai/blog/self-improving-intelligence-for-long-context-medical-reasoning); Harvey LAB 67.1→85.9% on Qwen3.6-27B (https://adaptionlabs.ai/blog/a-better-harness-can-unlock-smaller-models) | – |
| **Agentic checklists:** automatic data QC | +8–13% relative win rate (https://adaptionlabs.ai/blog/automated-data-quality-control-with-agentic-checklists) | Manual filtering |
- Market context: OpenAI is winding down its fine-tuning API (deprecation notice reportedly 7 May 2026, https://dev.to/moksh/openai-is-closing-fine-tuning-in-january-2027-here-is-where-to-train-instead-20mk; to verify).
- Continual learning at inference is **not** user-available yet.
- **Implication:** the notice translator built from existing parallel corpora fails rule 1, because Unsloth + Samanantar does it without Adaption. The showcase must start where **no data exists** and use Invent + Forge + Expand + Blueprint + AutoScientist end to end.

## LANGUAGE SUPPORT, TESTED LIVE (23 Nov, Translate estimate on a 5-row probe; dataset 1007b84a-624a-484a-a09e-a8efea91fbf4; script scripts/lang_probe.py)
- **Accepted:** hi, or, as, bn, **ks** (Kashmiri), **sd** (Sindhi), ne, **sa** (Sanskrit), **mai** (Maithili), **kok** (Konkani), **bho** (Bhojpuri). Estimate shows 1.0 credit for 5 rows (probably a minimum charge).
- **Rejected:** **sat (Santali), brx (Bodo)**, gom, doi (Dogri), mni (Manipuri). Script subtags such as "sat-Olck" are rejected too.
- Accepted only means the code is allowed; translation quality is still unknown.
- Benchmark headroom (IndicGenBench Flores en→X chrF++, NVIDIA+AI4Bharat Oct 2026, https://arxiv.org/pdf/2610.26006): Gemma-4-31B vs IndicTrans2 → Konkani 30.3 vs 41.7, Maithili 43.1 vs 49.4, Sanskrit 28.2 vs 30.0 (Bodo 19.5/44.0 and Santali 21.6/27.8 are out, because Adaption can't translate them). IndicParam (EMNLP 2026, https://huggingface.co/datasets/bharatgenai/IndicParam): GPT-5 averages 45% across low-resource Indic languages; no small-model score published.
- Sarvam-Translate is already an open Gemma3-4B fine-tune covering all 22 languages (https://huggingface.co/sarvamai/sarvam-translate), so "first 4B model for X" is taken. Our claim has to be the task and the measured gain, not coverage.

## REVISED LEAD IDEA: "Zero to model" for an Indian language with almost no AI data
- Language candidates (22 scheduled languages, all in IN22): **Maithili** (~13M speakers), **Santali** (~7M), Bodo, Konkani, Dogri. First check that they are in Adaption's 242 list.
- Pipeline: Invent (assistant behaviours described in English) → Forge (real government PDFs and textbooks in that language) → Expand translate/localize → Blueprint (keep numbers and names, register, safety) → agentic QC → AutoScientist on a 3–4B base → open weights on HF + Kaggle.
- Public tests: IN22 (translation), IndicGenBench (Google; 29 Indic languages including low-resource; summarisation, QA, translation). Compare base vs ours vs a frontier API.
- Panel fit: Hooker led Aya ("reach, not scale"); Uncharted criteria = under-resourced language + scarce open data.

## WHAT OTHERS BUILT (past Adaption challenges) AND HOW WE RANK
Current entrants of this challenge can't be seen: LinkedIn and X are unreadable logged out, and the HackCulture and Kaggle pages render with JS.
- **Carson Rodrigues, PolyChart: 1st place, Data & Viz, AutoScientist Part 2 ($4k).** A model scoring how much a chart lies (a signed "lie factor"). 828M LoRA; 2,430 rows plus a 20-chart atlas of real misleading charts; **200+ fine-tune jobs** through his own open-source AutoScientist API client; 85.9 held-out; released weights, datasets, Kaggle notebooks, two Zenodo papers (including a platform measurement audit: +13.4, CI 11.7–15.1, 10/10 seeds) and a live demo hosted on adaptionlabs.app. https://carsonrodrigues.com/adaption-autoscientist . Runner-up: Vinod Anbalagan (entry not described).
- **Jainam Shah, HelaLM-4B (Sinhala): 1st place, Language, AutoScientist Part 1.** Gemma-3-4b-it LoRA on Adaptive Data; 92.3% win rate vs base (300 prompts, 10 judges); code-switching 0/300 vs 84/300 for base; Belebele +3.6%; Llama-3.2-3B ablation broke; open weights, data and a HF Space demo. https://huggingface.co/Jainamshahhh/helalm-4b . **A low-resource language assistant has already won once**, so ours must be visibly different and deeper.
- **N Divij: 2nd place, Legal, Part 1** (contract NLI). https://www.divijworks.com/
- Team themes, ranked (from their posts and talks): (1) a small model trained well beats a big one, shown with a cost comparison; (2) anyone can build frontier AI ("access to the tools determines access to the questions"); (3) under-served languages ("moving a sample between languages is not translation", AI Singapore); (4) data quality and diversity ("diversity collapse"); (5) continual, gradient-free learning; (6) specialised fields and tasks a script can't check; (7) harness and interfaces (Visualize).
- **ChartAbstain (sadaf355):** Qwen3-4B-Base, dashboard Q&A that abstains; 4.1% → 63.3% strict; 1,970 synthetic rows; 24.5% of the adapted data failed the checker; single seed; placement not stated. https://github.com/sadaf355/ChartAbstain
- **Unbanked fraud narratives dataset (Uncharted entry):** 98 rows, synthetic. https://huggingface.co/datasets/Nachammai41/unbanked-fraud-narratives_with_reasoning
- **Part 2 judging criteria** (HackIndia listing, https://hackindia.org/2026/adaption-autoscientist-challenge-part-2-60000-prize-pool): measurable improvement over baseline; quality and originality of the adapted dataset; real-world impact; **depth of AutoScientist usage**; open-release quality.

| Entry | Improvement | Dataset originality | Real impact | AutoScientist depth | Release quality | /25 |
|---|---|---|---|---|---|---|
| PolyChart (winner) | 5 | 5 | 3 | 5 | 5 | 23 |
| ChartAbstain | 4 | 3 | 3 | 3 | 3 | 16 |
| Our old notice translator (plan) | 3 | 2 | 4 | 3 | 4 | 16 |
| **Our zero-data language model (plan, if fully executed)** | 3–4 | 5 | 5 | 5 | 5 | **23–24** |
- Lessons to copy: many runs with seeds and confidence intervals (depth, and it burns credits for the weekly prizes), an open-source client/harness, Kaggle notebooks, a short paper, a live demo, and real-world examples next to the synthetic ones.

## WORKING IDEA (23 Nov, superseded by the revised lead above): English → Odia / Assamese government-notice translator (small LLM)
- **Test set:** AI4Bharat IN22-Gen / IN22-Conv (chrF++). A 243M dedicated translation model averages 46.8 chrF++ en→Indic on IN22-Gen (WAT24, https://arxiv.org/pdf/2410.13443). IndicTrans2 is the strong specialist (https://arxiv.org/pdf/2305.16307).
- **Published small-LLM baseline:** arXiv 2610.18818 (https://arxiv.org/pdf/2610.18818) reports **Llama-3.2-3B-Instruct** and Qwen-2.5-3B on Odia and Assamese (zero-shot, 1K SFT, back-translation; chrF++). Llama-3.2-3B is an AutoScientist base, so we compare against that paper on the same model. TODO: confirm whether it uses IN22 and copy its per-language numbers.
- **Honest target:** beat the paper's 3B numbers and the zero-shot base. Report against IndicTrans2 honestly; it may stay ahead.
- **Seed data (real, public):** PIB sentence-aligned corpus (HF "pib", includes en-or; Assamese unconfirmed); Pralekha (PIB + Mann Ki Baat, CC BY 4.0, Odia but no Assamese, https://aikosh.indiaai.gov.in/home/datasets/details/pralekha.html); Samanantar (has as and or, https://huggingface.co/datasets/ai4bharat/samanantar); OdiEnCorp 2.0 (includes Odisha government websites).
- **Code gate:** block any translation where numbers, dates, amounts or proper names differ from the source; a clerk approves.

## 1. What Adaption is
- Adaption Labs, San Francisco. Founded by **Sara Hooker** (ex-VP Research at Cohere, led Cohere Labs/Aya, Google Brain, author of "On the Slow Death of Scaling") and **Sudip Roy** (CTO; ex-Google TFX/Pathways, Cohere inference).
- Raised a **$50M seed (Feb 2026)** led by Emergence Capital, with Mozilla Ventures, Fifty Years, Threshold, Neo and others. Fortune: https://fortune.com/2026/02/04/adaption-labs-50-million-seed-funding-emergence-captial-sara-hooker-sudip-roy-ai-models-that-learn-on-the-fly/
- Homepage: "An Intelligence Platform That Adapts at Every Layer… full stack platform for custom model training, data optimization, and continuous learning at inference." https://adaptionlabs.ai

### Products (docs: https://docs.adaptionlabs.ai)
| Product | What it does |
|---|---|
| Adaptive Data | Ingest (CSV/JSONL/Parquet/PDF/DOCX, HF, Kaggle), apply recipes (dedupe, prompt rephrase, reasoning traces), evaluate quality, export. "242 languages… 82% average improvement in data quality" |
| Expand | Augment, similar rows, **translate (242 languages), localize (country + language)**. 1 credit per 100 rows on top of adapt |
| Invent a Dataset | Generate a dataset from a description, with no seed data |
| Forge | Unstructured documents → training data |
| AutoScientist | "Set the objective. AutoScientist finds the recipe, runs the experiments, and trains a model on your task." SFT/DPO loop, up to 5 iterations; you download a LoRA checkpoint |
| Inference (Responses / OpenAI-compatible Chat) | Hosted models: deepseek-v4-flash, glm-5.2, qwen3.5-397b, gemma-4, SEA-LION… |

- Trainable bases include Qwen3.5-0.8B, Llama-3.2-3B, gemma-3-4b, gpt-oss-20b/120b, Llama-3.3-70B, Qwen3.5-122B. Minimum 1,000 rows for SFT, 12,000 for DPO, and 20,000 recommended.
- **Trained models are download-only** (LoRA tar), with no documented hosted inference for custom models. We host the model ourselves.

### Where credits actually burn
- Inference is **very cheap**: glm-5.2 costs 4.40 credits per 1M output tokens, and deepseek-v4-flash costs 0.14. Burning 2,000 credits on chat would take hundreds of millions of tokens, so it is not realistic.
- **Adapt (reasoning traces), Expand/translate on large row counts, and AutoScientist on large bases with 5 iterations** are the heavy jobs. The docs publish no rate, so call `estimate=True` before every run.

## 2. Vision, in their words
- "The next frontier of AI isn't about scale. It's about **reach**." (Uncharted Data Challenge, Apr 2026) https://adaptionlabs.ai/blog/the-uncharted-data-challenge
- "Bring Frontier AI to the World… Today's AI is expensive, static, and slow to change." (AutoScientist Challenge, Jun 2026) https://adaptionlabs.ai/blog/autoscientist-challenge
- Sudip Roy: "Our mission at Adaption is to enable all of these people to have more control over their AI end-to-end." He named users in "**underserved communities or underserved languages**" and enterprises with private data. Only "100 to 1,000 people in the world" can train frontier models: "what if we could… 1,000x that number?" https://thestartupproject.io/transcripts/ep125-transcript
- Hooker: "We have a handful of frontier labs that determine this set of AI models that are served the same way to everyone." https://techcrunch.com/2025/10/22/why-coheres-ex-ai-research-lead-is-betting-against-the-scaling-race
- **Public Sector Grant** (May 2026): platform access for "government offices, school districts, health clinics, emergency management centers… the taproots of society." https://adaptionlabs.ai/blog/publicsector-grant
- **AI Singapore pilot** (Aug 2026): 1M SEA-Instruct rows enhanced, plus 750k rows localized into Singapore Tamil, Malay, Burmese, Khmer and Lao "in under a month". https://adaptionlabs.ai/blog/ai-singapore-sovereign-ai-pilot
- Past challenge categories included **Agriculture**, healthcare, language, legal and personal finance. Uncharted judging: underserved domain, scarce open data, under-resourced language. No winners are published on their site.

**Read:** Adaption is the "small, cheap, custom model for the people the frontier labs serve badly" company. The mission-shaped entry is: a real community in an under-served language, real data, an AutoScientist model that beats the base model, and an open release.

## 3. Recommended idea: Farmie gets its own brain (Kisan model)
**Problem (one sentence):** When an Indian farmer asks a chatbot what to spray, it answers in stiff English-flavoured Hindi and sometimes names a pesticide that India has banned.

- **Real data:** the government's Kisan Call Centre transcripts, which hold farmers' real questions and the real answers from farm advisors, by district and month. data.gov.in: https://www.data.gov.in/resource/kisan-call-centre-kcc-transcripts-farmers-queries-answers and KCC-CHAKSHU (ICAR, about 40M calls since 2006): https://kcc-chakshu.icar.gov.in/
- **Adaption does the core work:** Adaptive Data cleans the KCC Q&A, adds reasoning traces, and translates and localizes it into Hindi plus one more language (for example Odia or Bhojpuri). AutoScientist trains a small model (Qwen3.5-0.8B or Llama-3.2-3B) that is cheap enough to run for a farmer helpline, plus a large one for comparison. These are exactly the heavy jobs that burn credits honestly.
- **Gatekeeper in code:** every answer goes through a hard check against India's banned and restricted pesticide list (49 molecules banned; paraquat ban notified July 2026, carbosulfan proposed). A banned name is blocked and replaced before the farmer hears it. The model proposes, code decides, and a KVK expert reviews flagged calls. Lists: https://en.wikipedia.org/wiki/List_of_banned_and_restricted_pesticides_in_India · banned insecticide still sold (Deccan Herald, Jan 2026): https://www.deccanherald.com/amp/story/india%2Fkarnataka%2Fbengaluru%2Finsecticide-banned-after-farmers-deaths-continues-to-be-sold-expert-3851528
- **Recurring job:** farmers call every season (KCC gets millions of calls a year per state).
- **Delivery:** plug the model into the existing **Farmie** Hindi voice assistant (B:/Projects/Farmie) as its crop-doctor brain, so real farmers can use it after the challenge.
- **Headline number (with Adaption vs without):** win rate on about 500 held-out real KCC questions against the advisor's real answer, base model vs the AutoScientist model, plus "banned-pesticide mentions: base X%, ours Y%, 0 reach the farmer."
- **Why only Adaption:** translating and localizing into 242 languages, plus automatic training, lets two students ship a custom Hindi/Odia farm model in a week. That is Sudip's "1,000x the people who can train models".
- **Risks:** the KCC download format and quality are unverified (answers are often short Hinglish); the weekly HackCulture winner may simply be whoever burns the most; we cannot host the custom model on Adaption, so we self-host the 0.8B or 3B LoRA.

### Alternatives considered
2. **ASHA worker visit assistant** (Hindi/Odia; national danger-sign rules hard-coded as referral triggers; public MoHFW modules). Strong Public Sector Grant fit, but higher medical risk and harder to validate quickly.
3. **Baaki worker-wage model** (re-use Baaki, train a model for wage-claim questions in regional languages). This was a team project, and the domain is narrower.

## 4. Validation before building (user's request)
Who to talk to: 5 to 8 farmers (family or village contacts, farmer WhatsApp groups), 1 to 2 agri-input dealers, and 1 KVK or agriculture-department officer.
Questions:
1. The last time you had a pest or disease problem, who did you ask, and how long did the answer take?
2. Have you called 1800-180-1551 (Kisan Call Centre)? What happened?
3. Have you used any app or chatbot for farming? What went wrong?
4. Who tells you which pesticide to buy? Has a dealer ever sold you something that didn't work or was "not allowed"?
5. Would you call a number and speak in your language to get an answer in under a minute? Which language and dialect?
6. (Show the demo answer.) Would you act on this? What would make you trust it?
Pass bar: at least 5 of 8 say the current answer is slow or unclear, and at least 4 would use voice in their language.

## 5. Calendar conflict (rule 8)
- **KaneCLI is due 26 Nov 23:59 IST** and overlaps Week 1. Finish Kane first; only kick off Adaption data jobs in the background on the 24th and 25th.
- Hackyard Adaption (6 Dec) and Innodata (6 Dec) share a deadline. Recommend **one**: Adaption (Hackyard plus weekly HackCulture, same project) or Innodata.
