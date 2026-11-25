---
base_model: Qwen/Qwen3.5-4B
library_name: peft
language: [or]
license: apache-2.0
tags: [odia, document-qa, grounded-qa, government, lora, adaption]
pipeline_tag: image-text-to-text
---

# Patra-4B (ପତ୍ର): an Odia government-notice assistant that keeps the numbers right

Patra reads a government notice, answers a question about it in Odia, copies every number, date and ₹ amount exactly as written, and replies **"ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ।"** ("this information is not in the given document") instead of guessing.

LoRA adapter (r 32) on Qwen3.5-4B, trained with Adaption AutoScientist on data built with Adaption Forge, Adaptive Data and hosted models. Entry to the Adaption × HackCulture Adaptive Intelligence Challenge. Code, data pipeline and every result: [GitHub repo, TBD].

## Results

**300 questions on notices issued after the training data (Sep–Nov 2026).** Provisional: native Odia readers are checking the gold answers.

| System | Wrong numbers / 100 answers | Numbers correct | Refuses unanswerable | Wrong refusals |
|---|---|---|---|---|
| Qwen3.5-4B base | 1.4 | 79.6% | 93.3% | 6.7% |
| **Patra-4B** | **0.0** | **94.7%** | 90.7% | **0.0%** |
| GLM-5.2 (API) | 0.0 | 91.5% | 97.3% | 0.4% |

**247 questions on scanned Odisha department letters (out of domain):** 0.0 wrong numbers per 100 answers (base 3.6, GLM-5.2 1.4); 85.9% numbers correct (base 77.6%, GLM-5.2 89.4%); refuses 92.0% of unanswerable questions (GLM-5.2 100%).

Bootstrap 95% CIs and all ablations are in the repo's FINDINGS.md.

## Prompt format

The model was trained on a single user turn (no separate system message):

```
ତୁମେ ପତ୍ର, ଜଣେ ସହାୟକ ଯିଏ କେବଳ ଦିଆଯାଇଥିବା ସରକାରୀ ଦସ୍ତାବିଜରୁ ଓଡ଼ିଆରେ ଉତ୍ତର ଦିଏ। ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜରେ ଯେପରି ଅଛି ସେପରି ଲେଖ। ଉତ୍ତର ଦସ୍ତାବିଜରେ ନ ଥିଲେ କୁହ: "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ।"

ଦସ୍ତାବିଜ:
<notice text>

ପ୍ରଶ୍ନ: <question>
```

## Usage

```python
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer
from peft import PeftModel

base = AutoModelForImageTextToText.from_pretrained("Qwen/Qwen3.5-4B", dtype=torch.float16, device_map="auto")
model = PeftModel.from_pretrained(base, "<hf-user>/patra-4b")
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
text = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False,
                               add_generation_prompt=True, enable_thinking=False)
enc = tok(text, return_tensors="pt").to(model.device)
out = model.generate(**enc, max_new_tokens=256, do_sample=False)
print(tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True))
```

Load the base with `AutoModelForImageTextToText`: the adapter keys target `model.language_model.*`, and loading with `AutoModelForCausalLM` silently attaches nothing.

## Training

- **Data:** 7,511 Odia question-answer rows (40% "not in document", including hard negatives: tempting questions whose answer the notice does not contain) from 3,168 PIB Bhubaneswar Odia press releases plus Odisha CMO and department notices read by Adaption Forge, all dated before 1 Sep 2026. Answers were rewritten with Adaption Adaptive Data under a Blueprint (exact numbers, document-only, simple Odia) and then audited in code: any rewrite that dropped or invented a number, or flipped a refusal, was reverted.
- **Training:** Adaption AutoScientist, instruction tuning, LoRA r 32 / alpha 64 on all attention and MLP projections, 4 epochs, lr 5e-5 cosine.
- **Hard rule in code:** every number in an answer must appear in the source notice (`patra/numbers.py`, handles Odia digits and Indian grouping). Used for data filtering and evaluation.

## Limitations

- Answers only from the text given. It is not a source of facts about schemes and should not be used without the notice.
- Scanned notices need OCR first (we used Adaption Forge). OCR errors pass straight through.
- On scanned department letters, frontier models still refuse unanswerable questions more often (100% vs 92%).
- Test labels are provisional until the native-reader check is complete.
- Not legal or official advice. Always check the original notice.

## Data sources

Press Information Bureau (PIB Bhubaneswar) Odia releases, Chief Minister's Office Odisha, and Government of Odisha department websites, used with source credit.
