"""Push Patra eval data/adapters to Kaggle as private datasets and run one GPU kernel per model.
Requires ~/.kaggle/kaggle.json. Usage: python kaggle/push.py data | run <tag...>"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

KAGGLE = str(Path(sys.executable).with_name("kaggle"))
_cfg = Path.home() / ".kaggle" / "kaggle.json"
USER = os.environ.get("KAGGLE_USERNAME") or (json.load(open(_cfg))["username"] if _cfg.exists() else
       subprocess.run([KAGGLE, "config", "view"], capture_output=True, text=True).stdout.split("username:")[1].split()[0])
ADAPTERS = {"run1": "models/run1_qwen35_4b", "run2": "models/run2_qwen35_4b_adapted", "run3": "models/run3_qwen35_2b_adapted",
            "dpo": "models/dpo_qwen35_4b", "hindi": "models/hindi_qwen35_4b", "telugu": "models/telugu_qwen35_4b",
            "run4": "models/run4_qwen35_2b_raw", "v2": "models/sftv2_qwen35_4b", "v2_2b": "models/sftv2_qwen35_2b",
            "dpo2": "models/dpov2_qwen35_4b", "dpo2_2b": "models/dpov2_qwen35_2b", "v2aug": "models/sftv2aug_qwen35_4b", "v3": "models/sftv3_qwen35_4b", "v3_2b": "models/sftv3_qwen35_2b", "v3think": "models/sftv3think_qwen35_4b"}
BASES = {"base": "Qwen/Qwen3.5-4B", "run1": "Qwen/Qwen3.5-4B", "run2": "Qwen/Qwen3.5-4B", "dpo": "Qwen/Qwen3.5-4B",
         "base2b": "Qwen/Qwen3.5-2B", "run3": "Qwen/Qwen3.5-2B", "hindi": "Qwen/Qwen3.5-4B", "telugu": "Qwen/Qwen3.5-4B",
         "run4": "Qwen/Qwen3.5-2B", "v2": "Qwen/Qwen3.5-4B", "v2_2b": "Qwen/Qwen3.5-2B", "dpo2": "Qwen/Qwen3.5-4B", "dpo2_2b": "Qwen/Qwen3.5-2B", "base_hi": "Qwen/Qwen3.5-4B", "base_te": "Qwen/Qwen3.5-4B", "v2aug": "Qwen/Qwen3.5-4B", "v3": "Qwen/Qwen3.5-4B", "v3_2b": "Qwen/Qwen3.5-2B", "v3think": "Qwen/Qwen3.5-4B"}


def sh(*a):
    a = (KAGGLE,) + a[1:] if a[0] == "kaggle" else a
    print("$", " ".join(a), flush=True)
    return subprocess.run(a, check=True, capture_output=True, text=True).stdout


def push_dataset(slug, folder, title):
    Path(folder, "dataset-metadata.json").write_text(json.dumps(
        {"title": title, "id": f"{USER}/{slug}", "licenses": [{"name": "CC-BY-4.0"}]}))
    try:
        sh("kaggle", "datasets", "create", "-p", folder, "-r", "zip")
    except subprocess.CalledProcessError:
        sh("kaggle", "datasets", "version", "-p", folder, "-m", "update", "-r", "zip")


def data():
    ev = Path("kaggle/eval_data"); ev.mkdir(exist_ok=True)
    shutil.copy("data/train/sft_val.jsonl", ev / "sft_val.jsonl")
    for name in ("val_v2.jsonl", "val_v2_hi.jsonl", "val_v2_te.jsonl"):
        if Path("data/train", name).exists():
            shutil.copy(Path("data/train", name), ev / name)
    for name in ("test_candidates.jsonl", "test_dept.jsonl"):
        if Path("data/test", name).exists():
            shutil.copy(Path("data/test", name), ev / name)
    if Path("data/test/patra_test.jsonl").exists():
        shutil.copy("data/test/patra_test.jsonl", ev / "patra_test.jsonl")
    push_dataset("patra-eval", str(ev), "Patra eval sets")
    lo = Path("kaggle/lora_data"); lo.mkdir(exist_ok=True)
    for tag, src in ADAPTERS.items():
        if Path(src).exists():
            shutil.copytree(src, lo / tag, dirs_exist_ok=True)
    push_dataset("patra-lora", str(lo), "Patra LoRA adapters")


EVAL_FILES = {"hindi": "val_v2_hi.jsonl", "telugu": "val_v2_te.jsonl", "base_hi": "val_v2_hi.jsonl",
              "base_te": "val_v2_te.jsonl"}


def run(tags, eval_file="val_v2.jsonl", wait=True):
    default_eval = eval_file
    for tag in tags:
        eval_file = EVAL_FILES.get(tag, default_eval)
        src = tag
        if tag.endswith("_t"):  # same model on the 300-question test candidates
            src, eval_file = tag[:-2], "test_candidates.jsonl"
        elif tag.endswith("_d"):  # Forge-read scanned department notices
            src, eval_file = tag[:-2], "test_dept.jsonl"
        k = Path(f"kaggle/kernels/{tag}"); k.mkdir(parents=True, exist_ok=True)
        code = Path("kaggle/patra_eval.py").read_text(encoding="utf-8")
        think = "os.environ['PATRA_THINK']='1'\n" if src.startswith("v3think") else ""
        env = (f"import os\nos.environ['PATRA_BASE']='{BASES[src]}'\nos.environ['PATRA_TAG']='{tag}'\n" + think +
               f"os.environ['PATRA_EVAL']='/kaggle/input/patra-eval/{eval_file}'\n"
               f"os.environ['PATRA_LORA']='{'' if src.startswith('base') else '/kaggle/input/patra-lora/' + src}'\n")
        (k / "run.py").write_text(env + code, encoding="utf-8")
        (k / "kernel-metadata.json").write_text(json.dumps({
            "id": f"{USER}/patra-eval-{tag.replace('_', '-')}", "title": f"patra-eval-{tag}", "code_file": "run.py", "language": "python",
            "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
            "dataset_sources": [f"{USER}/patra-eval", f"{USER}/patra-lora"]}))
        sh("kaggle", "kernels", "push", "-p", str(k))
    if not wait:
        return
    for tag in tags:
        while True:
            try:
                st = sh("kaggle", "kernels", "status", f"{USER}/patra-eval-{tag.replace('_', '-')}")
            except subprocess.CalledProcessError as e:
                st = "poll_error " + (e.stderr or "")[:200]
            print(tag, st.strip(), flush=True)
            if "complete" in st or "error" in st or "cancel" in st:
                break
            time.sleep(60)
        out = Path("runs/eval"); out.mkdir(parents=True, exist_ok=True)
        sh("kaggle", "kernels", "output", f"{USER}/patra-eval-{tag.replace('_', '-')}", "-p", str(out))


def fetch(tags):
    out = Path("runs/eval"); out.mkdir(parents=True, exist_ok=True)
    for tag in tags:
        slug = f"{USER}/patra-eval-{tag.replace('_', '-')}"
        print(tag, sh("kaggle", "kernels", "status", slug).strip(), flush=True)
        try:
            sh("kaggle", "kernels", "output", slug, "-p", str(out))
        except subprocess.CalledProcessError as e:
            print(tag, "output failed", (e.stderr or "")[:200])


if __name__ == "__main__":
    {"data": lambda: data(), "run": lambda: run(sys.argv[2:]), "push": lambda: run(sys.argv[2:], wait=False),
     "fetch": lambda: fetch(sys.argv[2:])}[sys.argv[1]]()
