"""Launch Forge extraction on uploaded document datasets, wait, download rows for inspection."""
import sys, time
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
for ds in sys.argv[1:]:
    print("launch", ds, c.datasets.launch_preprocessing(ds, preprocessing_mode="per_page"), flush=True)
pending = set(sys.argv[1:])
for i in range(120):
    for ds in list(pending):
        s = str(getattr(c.datasets.get_status(ds), "status", ""))
        if s in ("awaiting_input", "succeeded", "failed"):
            print(ds, "->", s, flush=True)
            pending.discard(ds)
            if s != "failed":
                try:
                    c.datasets.download(ds, file_format="csv").write_to_file(f"data/raw/forge_{ds[:8]}.csv")
                    print("downloaded", ds, flush=True)
                except Exception as e:
                    print("download not available yet:", str(e)[:200], flush=True)
    if not pending:
        break
    time.sleep(15)
print("left pending:", pending)
