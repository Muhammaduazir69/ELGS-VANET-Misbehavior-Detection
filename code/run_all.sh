#!/bin/bash
# Full rerun after the methods review: training -> detectors -> calibration -> S1 -> S2 -> ablation
set -e
cd "$(dirname "$0")"
rm -rf sim/results/s1 sim/results/s2 sim/results/abl
python3 ml/train_sim_detector.py > ../data/train_sim_detector.log 2>&1
python3 ml/calibrate_sprt.py > ../data/calibrate_sprt.log 2>&1
python3 ml/calibrate_onetier.py > ../data/calibrate_onetier.log 2>&1
echo CALIBRATED > sim/results_status.log
python3 sim/run_campaign.py s1 --jobs 9 > sim/results_s1.log 2>&1; echo S1_DONE >> sim/results_status.log
python3 sim/run_campaign.py s2 --jobs 9 > sim/results_s2.log 2>&1; echo S2_DONE >> sim/results_status.log
python3 sim/run_campaign.py abl --jobs 5 > sim/results_abl.log 2>&1; echo ABL_DONE >> sim/results_status.log
