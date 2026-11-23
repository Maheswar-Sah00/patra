"""Wait for a dataset run to finish, then download it as CSV. Usage: wait_download.py <dataset_id> <out.csv>"""
import sys, time
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
ds, out = sys.argv[1], sys.argv[2]
for i in range(240):
    st = c.datasets.get_status(ds)
    s = str(getattr(st, "status", ""))
    if i % 4 == 0:
        print(i, s, getattr(st, "progress", None), flush=True)
    if s in ("succeeded", "failed", "cancelled"):
        break
    time.sleep(15)
print("final", s, getattr(st, "error_data", None))
if s == "succeeded":
    c.datasets.download(ds, file_format="csv").write_to_file(out)
    print("saved", out)
