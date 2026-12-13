#!/bin/bash
# v2 rerun after recalibration on the shared, extended gate grid (training runs reused)
set -e
cd "$(dirname "$0")"
L=sim/results_v2_status.log; echo "RESTART $(date +%T)" >> $L
run() { python3 sim/run_campaign.py "$1" --jobs ${2:-9} > sim/results_$1.log 2>&1; echo "$1 DONE $(date +%T)" >> $L; }
run s1; run abl 5; run op; run op2; run sparse 3; run s2
for c in s1 s2 abl op; do python3 sim/analyze_sim.py $c > /dev/null 2>&1; done
python3 sim/gap_linkability.py > ../data/gap_linkability.log 2>&1 || true
python3 sim/handle_tracking.py > ../data/handle_tracking.log 2>&1 || true
echo "LOS ANALYZED $(date +%T)" >> $L
run utrain
PPMD_VARIANT=urban python3 ml/train_sim_detector.py > ../data/train_sim_detector_urban.log 2>&1
PPMD_VARIANT=urban python3 ml/calibrate_sprt.py > ../data/calibrate_sprt_urban.log 2>&1
run urban; run urban2
python3 sim/analyze_sim.py urban > /dev/null 2>&1
echo "ALL DONE $(date +%T)" >> $L
