#!/bin/bash
cd "$(dirname "$0")"
until grep -q PIPELINE_DONE sim/results_s1.log; do sleep 30; done
python3 sim/run_campaign.py sparse --jobs 3 > sim/results_sparse.log 2>&1
echo SPARSE_DONE >> sim/results_sparse.log
