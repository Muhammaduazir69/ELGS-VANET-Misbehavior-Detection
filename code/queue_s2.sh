#!/bin/bash
cd "$(dirname "$0")"
until grep -q SPARSE_DONE sim/results_sparse.log 2>/dev/null; do sleep 30; done
python3 sim/run_campaign.py s2 --jobs 9 > sim/results_s2.log 2>&1
echo S2_DONE >> sim/results_s2.log
python3 sim/run_campaign.py abl --jobs 5 > sim/results_abl.log 2>&1
echo ABL_DONE >> sim/results_abl.log
