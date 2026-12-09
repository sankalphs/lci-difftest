#!/bin/bash
# UT: fast venv template file times vs run ids in the private WSL state dirs.
for b in main base; do
  t=/var/tmp/ut-$b/tools/_lci/pip
  echo "$b template oldest $(find "$t" -printf '%TH:%TM:%TS\n' 2>/dev/null | sort | head -1 | cut -c1-8) newest $(find "$t" -printf '%TH:%TM:%TS\n' 2>/dev/null | sort | tail -1 | cut -c1-8) (local $(date +%Z))"
  ls /var/tmp/ut-$b/state/runs 2>/dev/null | head -5 | tr '\n' ' '; echo
done
