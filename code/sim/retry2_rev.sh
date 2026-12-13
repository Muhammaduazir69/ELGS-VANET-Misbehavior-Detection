#!/bin/bash
# reruns after the disk-full window (07:40-07:50) and anything else unfinished; done runs are skipped
cd "$(dirname "$0")"
PPMD_PORT_BASE=28000 python3 run_campaign.py first --jobs 8 > results_first_retry2.log 2>&1
PPMD_PORT_BASE=28000 python3 run_campaign.py epaf --jobs 8 > results_epaf_retry2.log 2>&1
PPMD_PORT_BASE=28000 python3 run_campaign.py tworsu --jobs 8 > results_tworsu_retry.log 2>&1
PPMD_PORT_BASE=28000 python3 run_campaign.py prop --jobs 8 > results_prop_retry.log 2>&1
