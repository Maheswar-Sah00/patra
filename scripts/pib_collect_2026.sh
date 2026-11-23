#!/usr/bin/env bash
# Collect PIB Bhubaneswar Odia releases: test pool (Sep-Nov 2026) first, then training months.
set -u
PY=.venv/Scripts/python
for m in 9 10 11 1 2 3 4 5 6 7 8; do
  $PY -I -X utf8 scripts/pib_scrape.py list 2026 $m || echo "list failed 2026-$m"
  $PY -I -X utf8 scripts/pib_scrape.py fetch 2026 $m || echo "fetch failed 2026-$m"
done
echo ALL_DONE
