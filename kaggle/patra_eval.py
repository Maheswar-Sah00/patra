"""Patra evaluation on a Kaggle GPU (T4 x2 or P100): base model vs base+Patra LoRA, same prompts.

Inputs (attach as Kaggle datasets):
  /kaggle/input/patra-eval/<eval>.jsonl     items: document, question, answerable, gold
  /kaggle/input/patra-lora/<run>/           AutoScientist LoRA checkpoint (adapter_config.json, adapter_model.safetensors)
Outputs:
  /kaggle/working/preds_<tag>.jsonl         one line per item with "pred"
Then score locally with: python scripts/score_preds.py preds_*.jsonl

Greedy decoding, max 256 new tokens, fp16 (T4 has no bf16). Prompts are built exactly like training (patra/fmt.py).
"""
import glob
import json
import os
import subprocess
import sys
import time

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=5.0", "peft>=0.17", "accelerate"], check=False)
import torch  # noqa: E402
import transformers  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402


def find(path):
    """Kaggle has mounted datasets at different depths over time; locate by the tail of the path."""
    if not path or os.path.exists(path):
        return path
    tail = "/".join(path.rstrip("/").split("/")[-2:])
    hits = sorted(glob.glob(f"/kaggle/input/**/{tail}", recursive=True))
    if not hits:
        raise FileNotFoundError(path)
    return hits[0]

BASE = os.environ.get("PATRA_BASE", "Qwen/Qwen3.5-4B")
EVAL = os.environ.get("PATRA_EVAL", "/kaggle/input/patra-eval/sft_val.jsonl")
LORA = os.environ.get("PATRA_LORA", "")  # empty -> base model only
TAG = os.environ.get("PATRA_TAG", "base")
BATCH = int(os.environ.get("PATRA_BATCH", "4"))
THINK = os.environ.get("PATRA_THINK") == "1"  # reasoning model: let it think, then strip <think>...</think>
MAXTOK = int(os.environ.get("PATRA_MAXTOK", "1024" if THINK else "256"))

ABSTAIN_OR = "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ।"
SYSTEM_OR = (
    "ତୁମେ ପତ୍ର, ଜଣେ ସହାୟକ ଯିଏ କେବଳ ଦିଆଯାଇଥିବା ସରକାରୀ ଦସ୍ତାବିଜରୁ ଓଡ଼ିଆରେ ଉତ୍ତର ଦିଏ। "
    "ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜରେ ଯେପରି ଅଛି ସେପରି ଲେଖ। "
    f"ଉତ୍ତର ଦସ୍ତାବିଜରେ ନ ଥିଲେ କୁହ: \"{ABSTAIN_OR}\""
)


def build_prompt(document, question):  # must match patra/fmt.py
    return f"{SYSTEM_OR}\n\nଦସ୍ତାବିଜ:\n{document.strip()}\n\nପ୍ରଶ୍ନ: {question.strip()}"


def main():
    tok = AutoTokenizer.from_pretrained(BASE)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    # Qwen3.5 checkpoints are image-text models; AutoScientist LoRA keys use model.language_model.*,
    # so load the full class or the adapter does not attach.
    try:
        from transformers import AutoModelForImageTextToText as Auto
    except ImportError:
        from transformers import AutoModelForCausalLM as Auto
    model = Auto.from_pretrained(BASE, dtype=torch.float16, device_map="auto")
    print("transformers", transformers.__version__, type(model).__name__, flush=True)
    if LORA:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, find(LORA))
        lora_b = [m for n, m in model.named_parameters() if "lora_B" in n]
        nonzero = sum(1 for m in lora_b if m.abs().sum().item() > 0)
        print(f"LoRA attached: {len(lora_b)} lora_B tensors, {nonzero} non-zero", flush=True)
        if not lora_b or nonzero == 0:
            raise SystemExit("LoRA did not attach")
        model = model.merge_and_unload()
    model.eval()

    items = [json.loads(l) for l in open(find(EVAL), encoding="utf-8")]
    out_path = f"/kaggle/working/preds_{TAG}.jsonl"
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["i"] for l in open(out_path, encoding="utf-8")}
    t0 = time.time()
    with open(out_path, "a", encoding="utf-8") as f:
        todo = [(i, it) for i, it in enumerate(items) if i not in done]
        for b in range(0, len(todo), BATCH):
            chunk = todo[b: b + BATCH]
            texts = []
            for _, it in chunk:
                msgs = [{"role": "user", "content": it.get("prompt") or build_prompt(it["document"], it["question"])}]
                try:
                    texts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                                         enable_thinking=THINK))
                except TypeError:
                    texts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True))
            enc = tok(texts, return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=MAXTOK, do_sample=False, pad_token_id=tok.pad_token_id)
            for (i, it), g in zip(chunk, gen):
                raw = tok.decode(g[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
                pred = raw.split("</think>")[-1].strip() if THINK else raw
                f.write(json.dumps({"i": i, **it, "pred": pred, "model": f"{BASE}+{TAG}"}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{b + len(chunk)}/{len(todo)} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
