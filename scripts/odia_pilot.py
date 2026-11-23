"""Real (paid) pilot: translate the 5-row probe dataset into Odia, then download the result for a native-speaker check."""
import time, sys
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
SRC = "1007b84a-624a-484a-a09e-a8efea91fbf4"
est = c.datasets.translate(SRC, sample_rate=1.0, languages=["or"], estimate=True)
print("estimate:", est)
r = c.datasets.translate(SRC, sample_rate=1.0, languages=["or"])
new_id = getattr(r, "dataset_id", None) or getattr(r, "id", None)
print("launched:", r)
for i in range(120):
    st = c.datasets.get_status(new_id)
    s = str(getattr(st, "status", st))
    print(i, s, flush=True)
    if s in ("succeeded", "failed", "cancelled"):
        break
    time.sleep(15)
if s == "succeeded":
    c.datasets.download(new_id, file_format="csv").write_to_file("data/probe/odia_pilot.tar.gz")
    print("downloaded data/probe/odia_pilot.tar.gz")
