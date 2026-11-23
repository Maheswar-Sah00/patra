# Running Patra evals on Kaggle (free T4 GPU)

One-time: put your Kaggle API token at `C:\Users\<you>\.kaggle\kaggle.json` (kaggle.com → Settings → API → Create New Token).

```
python kaggle/push.py data   # uploads eval sets (val/test) and LoRA adapters as private Kaggle datasets
python kaggle/push.py run base run1 run2 run3 dpo   # pushes one private GPU notebook per model, waits, downloads preds
python scripts/score_preds.py runs/eval/preds_*.jsonl
```
Everything is private until release day.
