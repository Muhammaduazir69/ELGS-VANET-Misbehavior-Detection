#!/bin/bash
# reruns runs killed between 03:58 and 04:01 (external kill of veins_launchd); finished runs are skipped
cd "$(dirname "$0")"
while pgrep -f "run_campaign.py (first|epaf)" > /dev/null; do sleep 60; done
PPMD_PORT_BASE=25000 python3 run_campaign.py first --jobs 4 > results_first_retry.log 2>&1
PPMD_PORT_BASE=25000 python3 run_campaign.py epaf --jobs 4 > results_epaf_retry.log 2>&1
