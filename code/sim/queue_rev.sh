#!/bin/bash
# revision campaigns (JSAN major revision, Nov 2026), run in priority order
cd "$(dirname "$0")"
for c in abl2 logeval inter prop; do
  PPMD_PORT_BASE=22000 python3 run_campaign.py $c --jobs 6 > results_$c.log 2>&1
done
