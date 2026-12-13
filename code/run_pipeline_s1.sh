#!/bin/bash
# training campaign -> detector -> SPRT calibration -> Scenario 1
set -e
cd "$(dirname "$0")"
rm -rf sim/results/train sim/results/s1
python3 sim/run_campaign.py train --jobs 9 > sim/results_train.log 2>&1
python3 ml/train_sim_detector.py > ../data/train_sim_detector.log 2>&1
python3 ml/calibrate_sprt.py > ../data/calibrate_sprt.log 2>&1
python3 sim/run_campaign.py s1 --jobs 9 > sim/results_s1.log 2>&1
echo PIPELINE_DONE >> sim/results_s1.log
