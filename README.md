# Patra (ପତ୍ର): a small Odia model that keeps the numbers right

**Patra reads a government notice it has never seen, answers a citizen's question in Odia, copies every number exactly, and says "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ" (*this is not in the document*) instead of guessing.**

Built for the [Adaptive Intelligence Challenge](https://hackculture.io/hackathons/adaptive-intelligence-challenge) by Adaption × HackCulture. Open weights: *TBD (Hugging Face, Kaggle)*.

## Why
Odia has 40M+ speakers and little web text. Citizens, Common Service Centre operators and ASHA workers ask daily about schemes: *how much, who is eligible, until when*. General models answer fluently, but numbers are where they slip. Fact-memorising assistants go stale the day a new notice is issued. Patra answers **from the document in front of it**.

## Headline result
**300 questions on notices issued after the training data** (Sep–Nov 2026). Provisional: two native Odia readers are still checking the gold answers.

| System | Wrong numbers / 100 answers | Numbers correct | Refuses unanswerable questions | Wrong refusals |
|---|---|---|---|---|
| Qwen3.5-2B base | 15.5 | 76.9% | 6.7% | 2.2% |
| **Patra-2B (SFT v2)** | **0.4** | **88.0%** | **80.0%** | 1.8% |
| Qwen3.5-4B base | 1.4 | 79.6% | 93.3% | 6.7% |
| **Patra-4B (SFT v2)** | **0.0** | **94.7%** | 90.7% | **0.0%** |
| GLM-5.2 (frontier API) | 0.0 | 91.5% | 97.3% | 0.4% |
| Qwen3.5-397B (API) | 0.0 | 90.2% | 97.3% | 0.4% |

95% bootstrap CIs for every cell are in [FINDINGS.md](FINDINGS.md).

**Out-of-domain check, 247 questions on scanned Odisha department letters (read by Forge, never in training):** Patra-4B makes 0.0 wrong numbers per 100 answers (base 3.6, GLM-5.2 1.4) and gets 85.9% of numbers right (base 77.6%). Frontier models still lead here on numbers correct (89–92%) and on refusing unanswerable questions (94–100% vs 92%).

**Why Odia needs this:** on the same 465 validation questions translated with Adaption Translate, untrained Qwen3.5-4B gets 88.8% of numbers right in Hindi and 88.9% in Telugu, but only 78.9% in Odia.

## Why this only works on Adaption
1. **Forge reads Odisha's own PDFs; standard tools can't.** On Chief Minister's Office releases, `pypdf` returns "ମୁଖȻମſୀŋ କାଯƽȻାଳୟ" (82 misordered vowel signs in one release). Forge returns clean "ମୁଖ୍ୟମନ୍ତ୍ରୀଙ୍କ କାର୍ଯ୍ୟାଳୟ" with **0**. Without that, there is no state-scheme data to train or test on.
2. **Adaptive Data + Blueprint** encode the rules (exact numbers, document-only, refuse when absent, simple Odia) into the data, and our number gate audits every rewrite. Same 4B model, same questions, original rows vs Adaptive Data rows: refusing unanswerable questions on the 300 new notices rises from **73.3% to 81.3%**, and SFT v2 (Adaptive Data plus hard negatives) takes it to 90.7%.
3. **AutoScientist** trains SFT and **SFT → DPO on our own 16,006 verified preference pairs** (wrong number vs right number, false refusal vs answer, invented vs refusal). As far as we can tell, this is the first public SFT→DPO run on the platform.
4. **Translate** built the Hindi and Telugu control sets that show the Odia gap, and trained matching control models.
5. **Hosted models** (including gemma-4-31b-it vision, which triaged 155 scanned PDFs by language before we spent Forge credits) generated and checked the Q&A; even they invented a number in 19 of ~4,870 answers (0.4%) when told to copy exactly, and the gate removed all of them.

## How it works
```
PIB Bhubaneswar Odia releases (3,168, Jan–Nov 2026) + CMO Odisha PDFs (84, via Forge)
  └─ split by date: train < 1 Sep 2026 ≤ test
      └─ Q&A generation (Adaption-hosted models) → code checks: verbatim evidence, every number in source, Odia script
          └─ 7,511 SFT rows (40% "not in document", incl. hard negatives) + 16,006 DPO pairs
              └─ Adaptive Data (Blueprint) → our audit → AutoScientist (Qwen3.5-4B / 2B)
                  └─ eval: number gate + bootstrap 95% CIs, test labelled by 2 native readers
```
The **number gate** (`patra/numbers.py`) treats ୧୯,୦୦୦ = 19,000 = 19000, handles Indian grouping (1,00,000), and ignores list markers. It is the hard rule in code: an answer with a number not in the source is flagged.

## Honest notes
See [FINDINGS.md](FINDINGS.md) for everything that went wrong or surprised us, including Adaption's own translation flipping a yes/no answer, `hallucination_mitigation` being web-search grounding (the wrong tool for document-only answers), and frontier models scoring well on clean validation data.

## Reproduce
```
pip install -r requirements.txt   # adaption, requests, beautifulsoup4, lxml, pypdf, pytest
pytest -q                          # 16 tests
python scripts/pib_scrape.py list 2026 10 && python scripts/pib_scrape.py fetch 2026 10
python scripts/gen_qa.py --split train --n 850 --model deepseek-v4-flash --out data/qa/train_deepseek.jsonl
python scripts/build_train.py data/qa/train_*.jsonl && python scripts/build_pairs.py
python scripts/run_adaption.py train data/train/sft_train.csv --model Qwen/Qwen3.5-4B
python scripts/eval_hosted.py --model glm-5.2 --data data/train/sft_val.jsonl --out runs/eval/val_glm.jsonl
```

## Data sources and licence
Press Information Bureau (PIB Bhubaneswar) Odia releases and Chief Minister's Office, Odisha press releases, used with source credit. We release questions, answers and source URLs; see each source's terms. Code: MIT.
