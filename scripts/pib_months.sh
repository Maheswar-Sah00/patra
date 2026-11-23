#!/usr/bin/env bash
# fetch a set of 2026 months (resumable; safe to run alongside the main collector)
PY=.venv/Scripts/python
for m in "$@"; do
  [ -f data/raw/pib/list_2026_$(printf %02d $m).jsonl ] || $PY -I -X utf8 scripts/pib_scrape.py list 2026 $m
  $PY -I -X utf8 scripts/pib_scrape.py fetch 2026 $m
done
echo DONE "$@"
