#!/bin/bash
# resume v2 from the urban variant (campaign blocks restored)
set -e
cd "$(dirname "$0")"
L=sim/results_v2_status.log; echo "RESUME URBAN $(date +%T)" >> $L
run() { python3 sim/run_campaign.py "$1" --jobs ${2:-9} > sim/results_$1.log 2>&1; echo "$1 DONE $(date +%T)" >> $L; }
run utrain
PPMD_VARIANT=urban python3 ml/train_sim_detector.py > ../data/train_sim_detector_urban.log 2>&1
PPMD_VARIANT=urban python3 ml/calibrate_sprt.py > ../data/calibrate_sprt_urban.log 2>&1
echo "URBAN CALIBRATED $(date +%T)" >> $L
run urban; run urban2
python3 sim/analyze_sim.py urban > /dev/null 2>&1
echo "ALL DONE $(date +%T)" >> $L
