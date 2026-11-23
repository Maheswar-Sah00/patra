"""Forge an uploaded document dataset per page, then adapt with a universal prompt over ALL Forge columns so the rows
can be downloaded and inspected. Usage: forge_view.py <dataset_id> <out.csv>"""
import sys, time
from dotenv import load_dotenv
load_dotenv(".env")
from adaption import Adaption
c = Adaption()
ds, out = sys.argv[1], sys.argv[2]
if "--adapt-only" not in sys.argv:
    print(c.datasets.launch_preprocessing(ds, preprocessing_mode="per_page"), flush=True)
    time.sleep(20)
while str(c.datasets.get_status(ds).status) == "pending":
    time.sleep(15)
print("extracted:", c.datasets.get_status(ds), flush=True)
cols = ["title", "section_header", "text", "list_item", "table", "key_value", "header", "footer"]  # "figure" can be flagged as images
up = ("ଏହି ସରକାରୀ ଦସ୍ତାବିଜର ମୁଖ୍ୟ ତଥ୍ୟଗୁଡ଼ିକୁ ସରଳ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ। ସମସ୍ତ ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜ ପରି ରଖନ୍ତୁ। "
      "(Summarise the key facts of this document in simple Odia, keeping numbers exactly.)")
for attempt in range(len(cols)):
    try:
        r = c.datasets.adapt(ds, column_mapping={"universal_prompt": up, "context": cols})
        break
    except Exception as e:
        msg = str(e)
        print("adapt error:", msg[:300], flush=True)
        if "image column" in msg:
            bad = msg.split('image column "')[1].split('"')[0]
            cols = [x for x in cols if x != bad]
        elif "Available columns:" in msg:
            avail = msg.split("Available columns:")[1].split("'")[0].replace('"', "").replace("}", "")
            avail = [x.strip() for x in avail.split(",")]
            cols = [x for x in cols if x in avail] or avail
        else:
            raise
nid = r.dataset_id or ds
print("adapt run", r, flush=True)
while str(c.datasets.get_status(nid).status) not in ("succeeded", "failed", "cancelled"):
    time.sleep(20)
print("final", c.datasets.get_status(nid), flush=True)
c.datasets.download(nid, file_format="csv").write_to_file(out)
print("saved", out)
