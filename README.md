<p align="center">
  <img src="assets/banner.png" alt="Patra (ପତ୍ର): Odia answers from Odisha government notices, with every number exact" width="100%">
</p>

<p align="center">
  <a href="https://huggingface.co/Maheswar01/patra-4b"><img src="https://img.shields.io/badge/🤗%20Hugging%20Face-patra--4b-ffbd45?style=for-the-badge" alt="Hugging Face"></a>
  <a href="https://www.kaggle.com/datasets/maheswar1029/patra-4b"><img src="https://img.shields.io/badge/Kaggle-patra--4b-20beff?style=for-the-badge&logo=kaggle&logoColor=white" alt="Kaggle"></a>
  <a href="https://hackculture.io/hackathons/adaptive-intelligence-challenge"><img src="https://img.shields.io/badge/Adaption%20×%20HackCulture-Adaptive%20Intelligence-ef7d1a?style=for-the-badge" alt="Adaptive Intelligence Challenge"></a>
  <img src="https://img.shields.io/badge/licence-MIT-3b3fa0?style=for-the-badge" alt="MIT">
</p>

<h3 align="center">Reads a government notice it has never seen, answers a citizen's question in Odia,<br>copies every number exactly, and says <i>"ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ"</i> (this is not in the document) instead of guessing.</h3>

---

## ✨ At a glance

<table>
<tr>
<td align="center" width="25%"><h2>0.0</h2>wrong numbers per 100 answers<br><sub>300 questions on brand-new notices</sub></td>
<td align="center" width="25%"><h2>94.7%</h2>numbers correct<br><sub>GLM-5.2: 91.5%</sub></td>
<td align="center" width="25%"><h2>0.0%</h2>wrong refusals<br><sub>base model: 6.7%</sub></td>
<td align="center" width="25%"><h2>💻</h2>runs offline<br><sub>on a laptop CPU (GGUF)</sub></td>
</tr>
</table>

## 🎯 Why Patra

Odia has **40M+ speakers** and very little web text. Citizens, Common Service Centre operators and ASHA workers ask every day about schemes: *how much, who is eligible, until when*. General models answer fluently, but numbers are where they slip, and fact-memorising assistants go stale the day a new notice is issued. **Patra answers from the document in front of it.**

## 🔄 How it answers

<p align="center"><img src="assets/workflow.png" alt="Notice in → question → Patra reads → number gate checks" width="100%"></p>

## 🏗️ System architecture

<p align="center"><img src="assets/architecture.png" alt="Data (sources → Forge → hosted models → number gate) → Training (Adaptive Data → train set → AutoScientist → Patra-4B) → Serving (question → Patra → number gate → answer)" width="100%"></p>

| Stage | What happens | Built on |
|---|---|---|
| **1 · Data** | 3,168 PIB Bhubaneswar Odia releases (Jan–Nov 2026) + CMO Odisha, department and district PDFs, split by date: train < 1 Sep 2026 ≤ test | Adaption **Forge** reads Odisha PDFs and scans |
| | Q&A generated, then checked in code: verbatim evidence, every number in the source, Odia script | Adaption **hosted models** |
| **2 · Training** | Answers rewritten under a Blueprint (exact numbers, document-only, simple Odia), audited, reverted if a number changes | Adaption **Adaptive Data** |
| | 7,511 SFT rows (40% "not in document", hard negatives) + 16,006 DPO preference pairs → LoRA r32 on Qwen3.5-4B / 2B | Adaption **AutoScientist** |
| **3 · Serving** | GPU with PEFT, or laptop CPU with llama.cpp and the GGUF LoRA; every answer checked by the number gate | [`patra/numbers.py`](patra/numbers.py) |

> **The number gate** treats ୧୯,୦୦୦ = 19,000 = 19000, handles Indian grouping (1,00,000) and ignores list markers. It is a hard rule in code: an answer with a number not in the source is flagged.

## 📊 Results

**300 questions on notices issued after the training data (Sep–Nov 2026).**

| System | Wrong numbers / 100 answers ↓ | Numbers correct ↑ | Refuses unanswerable ↑ | Wrong refusals ↓ |
|---|:---:|:---:|:---:|:---:|
| Qwen3.5-2B base | 15.5 | 76.9% | 6.7% | 2.2% |
| **Patra-2B** | **0.4** | **88.0%** | **80.0%** | 1.8% |
| Qwen3.5-4B base | 1.4 | 79.6% | 93.3% | 6.7% |
| 🏆 **Patra-4B** | **0.0** | **94.7%** | 90.7% | **0.0%** |
| GLM-5.2 (frontier API) | 0.0 | 91.5% | 97.3% | 0.4% |
| Qwen3.5-397B (API) | 0.0 | 90.2% | 97.3% | 0.4% |

**Scanned Odisha department letters (247 questions, read by Forge, never in training):** Patra-4B makes **0.0** wrong numbers per 100 answers (base 3.6, GLM-5.2 1.4) and gets **85.9%** of numbers right (base 77.6%).

**Why Odia needs this:** on the same 465 questions translated with Adaption Translate, untrained Qwen3.5-4B gets 88.8% of numbers right in Hindi and 88.9% in Telugu, but only **78.9% in Odia**.

95% bootstrap confidence intervals for every cell and all ablations: [FINDINGS.md](FINDINGS.md).

## 🧩 Why this only works on Adaption

1. **Forge reads Odisha's own PDFs.** On Chief Minister's Office releases, `pypdf` returns "ମୁଖȻମſୀŋ କାଯƽȻାଳୟ" (82 misordered vowel signs in one release). Forge returns clean "ମୁଖ୍ୟମନ୍ତ୍ରୀଙ୍କ କାର୍ଯ୍ୟାଳୟ" with **0**.
2. **Adaptive Data + Blueprint** put the rules into the data. Same 4B model, same questions: refusing unanswerable questions rises from **73.3% → 81.3%** with Adaptive Data rows, and to **90.7%** with Adaptive Data plus hard negatives.
3. **AutoScientist** trains SFT and **SFT → DPO on 16,006 verified preference pairs** (wrong number vs right number, false refusal vs answer, invented vs refusal).
4. **Translate** built the Hindi and Telugu control sets that measure the Odia gap.
5. **Hosted models**, including gemma-4-31b-it vision, generated and checked the Q&A and triaged 155 scanned PDFs by language before Forge credits were spent.

## 🚀 Quick start

```python
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer
from peft import PeftModel

base = AutoModelForImageTextToText.from_pretrained("Qwen/Qwen3.5-4B", dtype=torch.float16, device_map="auto")
model = PeftModel.from_pretrained(base, "Maheswar01/patra-4b")
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
```

Prompt format and a full example: [model card](https://huggingface.co/Maheswar01/patra-4b). Offline laptop build: [`demo/run_offline.bat`](demo/run_offline.bat).

## 🔁 Reproduce

```bash
pip install -r requirements.txt
pytest -q
python scripts/pib_scrape.py list 2026 10 && python scripts/pib_scrape.py fetch 2026 10
python scripts/gen_qa.py --split train --n 850 --model deepseek-v4-flash --out data/qa/train_deepseek.jsonl
python scripts/build_train.py data/qa/train_*.jsonl && python scripts/build_pairs.py
python scripts/run_adaption.py train data/train/sft_train.csv --model Qwen/Qwen3.5-4B
python scripts/eval_hosted.py --model glm-5.2 --data data/train/sft_val.jsonl --out runs/eval/val_glm.jsonl
```

## 📚 Data sources and licence

Press Information Bureau (PIB Bhubaneswar) Odia releases, Chief Minister's Office Odisha and Government of Odisha department and district websites, used with source credit. Code: MIT. Model weights: Apache-2.0.

<p align="center"><sub>Built for the Adaptive Intelligence Challenge by <b>Adaption</b> × <b>HackCulture</b></sub></p>
