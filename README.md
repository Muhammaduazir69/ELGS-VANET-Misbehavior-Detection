# Epoch-Linkable Group Signatures for Privacy-Preserving Misbehavior Detection in VANETs

[![Data DOI](https://img.shields.io/badge/figshare-10.6084%2Fm9.figshare.35308339-blue)](https://doi.org/10.6084/m9.figshare.35308339)
![OMNeT++ 6.0.3](https://img.shields.io/badge/OMNeT%2B%2B-6.0.3-orange)
![Veins 5.3.1](https://img.shields.io/badge/Veins-5.3.1-green)
![SUMO 1.18](https://img.shields.io/badge/SUMO-1.18-lightgrey)
![License: MIT](https://img.shields.io/badge/code-MIT-yellow)

Code, simulation scenario and processed results for the article

> **Bassma G. Aldahlan and Muhammad Uzair**, "Epoch-Linkable Group Signatures for Privacy-Preserving
> Misbehavior Detection in Vehicular Ad Hoc Networks," submitted to *Computer Communications* (Elsevier), 2026.

The full deposit is on figshare: <https://doi.org/10.6084/m9.figshare.35308339>. It holds this code with the
processed results, plus the raw OMNeT++ output of all 650 runs and the VeReMi-derived features, which are too
large for GitHub.

## The problem

A misbehavior detector at a roadside unit (RSU) works best when it can tell which beacons come from the same
sender, so that it can check a vehicle's history for physical consistency. Location privacy asks for the
opposite: messages should not be linkable over long stretches of road. Fully anonymous group signatures give
up linking altogether. IEEE 1609.2 pseudonyms leave the change policy to each vehicle.

## The idea

**Epoch-linkable group signatures (ELGS)** make linkability a protocol parameter.

* Once per epoch of `L` seconds, a vehicle certifies a fresh ECDSA signing key with a BBS04 short group
  signature extended by an epoch tag `T4 = H(e)^x`. The tag is constant within the epoch and unlinkable across
  epochs for verifiers and eavesdroppers, provided the MAC address also changes at each boundary.
* RSUs group beacons by tag and score each sender with a random forest over identity-free features.
* A two-tier gate and a context-stratified sequential probability ratio test (SPRT) decide when to ask the
  authority to open a signature. The test runs only on evidence the suspect signed itself.
* Revocation pushes the revoked member's future tags into a cuckoo filter at every RSU, so a revocation check
  costs O(1).

![System model](docs/figures/fig_system.png)

## Main results (from the article)

| Result | Value |
|---|---|
| VeReMi detection F1, no linking (`L = 0`) | 0.784 |
| VeReMi detection F1, 10 s epochs | 0.915 |
| VeReMi detection F1, unbounded linking | 0.945 |
| Falsified beacons accepted at 0.5% of honest drivers opened (closed loop, line of sight): ELGS, 30 s epochs | 1.54% |
| Same, IEEE 1609.2 pseudonyms (PKI) | 1.61% (statistically matched) |
| Same, untracked fully anonymous group signatures (GS) | 4.62% |
| ELGS epoch-certificate sign / verify (BLS12-381, one core) | 1.70 ms / 1.84 ms |
| Per-beacon ECDSA P-256 sign / verify | 18.2 us / 50.6 us |
| Cuckoo-filter revocation lookup | 60 ns |

With building shadowing (172 building blocks used as radio obstacles), pseudonyms kept somewhat lower
exposure than ELGS. The article reports this as a measured trade-off, not as a deployable system.

![Linkability trade-off](docs/figures/fig_tradeoff.png)

## Simulation screenshots

The two pictures below are unedited OMNeT++ 6.0.3 Qtenv screen captures. They come from Scenario S1 with the
ELGS scheme, seed 1, a 20% attacker share and 30 s epochs, taken at about t = 121 s of simulated time. The
first shows the JubST (Al-Jubail) downtown road network with the RSUs, the vehicles moved by SUMO through
TraCI, the authority and the Veins scenario manager. The second shows the inside of one RSU (application,
IEEE 802.11p NIC, mobility) and its event log, where beacons arrive, pass verification and reach the detector.

![Qtenv network overview](docs/screenshots/qtenv_network_overview.png)

![Qtenv RSU internals](docs/screenshots/qtenv_rsu_internals.png)

The road network and RSU placement:

![Road network](docs/figures/fig_map.png)

## Simulation setup

| Item | Setting |
|---|---|
| Simulator | OMNeT++ 6.0.3, Veins 5.3.1 (IEEE 802.11p / 1609.4), SUMO 1.18 through TraCI |
| Road network | Downtown crop of the JubST (Al-Jubail, Saudi Arabia) SUMO scenario |
| RSUs | 12, positions in `code/sim/sumo/rsu_positions*.txt` |
| Beacons | 5 Hz, IEEE 1609.2 / SAE J2945/1 framing, full certificate on every fifth beacon |
| Channel | Two-ray interference path loss, Nakagami fading; obstacle shadowing in the urban variant |
| Schemes | ELGS (this work), IEEE 1609.2 pseudonyms (PKI), BBS04 fully anonymous group signatures (GS), EPAF (re-implemented baseline) |
| Attacks | Constant position, constant offset, random position, random offset, eventual stop, Sybil ghost vehicles |
| Detectors | Random forest per scheme, trained on separate seeds (101-103) and separate SUMO demand files |
| Runs | 650 closed-loop runs in total |

## Repository layout

| Path | Content |
|---|---|
| `code/crypto/` | ELGS signature (BBS04 plus epoch tag) on the mcl BLS12-381 library, cuckoo filter, correctness tests and microbenchmarks |
| `code/sim/ppmd/src/` | OMNeT++ modules: `VehicleApp` (beaconing, signing, attacks), `RsuApp` (verification, detector, gate, SPRT, revocation filter), `Authority` (opening, revocation push), message definitions and NED files |
| `code/sim/ppmd/simulations/` | Base configuration, obstacle and analogue-model XML for the urban variant |
| `code/sim/sumo/` | JubST downtown network, demand files per density and seed, RSU positions, Veins launch files |
| `code/sim/run_campaign.py` | Campaign driver: one worker per run, each with its own `veins_launchd` port |
| `code/sim/analyze_sim.py`, `handle_tracking.py`, `gap_linkability.py` | Per-run metrics from the scalar files and authority logs; tracking and gap analyses |
| `code/ml/` | VeReMi feature extraction and evaluation, RSU detector training, SPRT and gate calibration |
| `code/figs/` | System diagrams and `make_results.py`, the single source of every table, figure and number in the article |
| `data/` | Cryptographic benchmark, trained detector summaries, validation scores, per-run result tables, VeReMi evaluation outputs |
| `docs/` | Screenshots and figures used in this README |

## Requirements

* OMNeT++ 6.0.3 and Veins 5.3.1
* SUMO 1.18.0
* mcl (BLS12-381), built at commit 828c956; OpenSSL 3; GMP
* Python 3.13 with NumPy, SciPy, pandas, scikit-learn 1.8.0 and Matplotlib
* The VeReMi dataset (van der Heijden, Lukaseder and Kargl, SecureComm 2018), from its authors

## Setup

```bash
./setup_paths.sh                                   # point the Veins launch files at code/sim/sumo
export OMNETPP_ROOT=/path/to/omnetpp-6.0.3
export VEINS_HOME=/path/to/veins-5.3.1
make -C code/crypto MCL=/path/to/mcl
cd code/sim/ppmd/src && make MODE=release VEINS_HOME=$VEINS_HOME && cd -
```

## Reproduction

```bash
taskset -c 2 code/crypto/bench 2000 > data/crypto_bench.json      # cryptographic costs

code/ml/extract_all.sh ~/datasets/VeReMi/features                  # VeReMi features
python3 code/ml/veremi_eval.py ~/datasets/VeReMi/features          # linkability-window sweep

python3 code/sim/run_campaign.py train --jobs 9                    # detector training runs, seeds 101-103
python3 code/ml/train_sim_detector.py && python3 code/ml/calibrate_sprt.py && python3 code/ml/calibrate_onetier.py
python3 code/sim/run_campaign.py s1 --jobs 9                       # Scenario S1
python3 code/sim/run_campaign.py s2 --jobs 9                       # Scenario S2
python3 code/sim/run_campaign.py abl --jobs 5                      # gate ablation
python3 code/sim/analyze_sim.py s1 && python3 code/sim/analyze_sim.py s2 && python3 code/sim/analyze_sim.py abl
python3 code/sim/handle_tracking.py && python3 code/sim/gap_linkability.py

python3 code/figs/make_results.py      # writes manuscript/generated/*.tex and manuscript/figures/*.pdf
```

Further campaigns used in the article: `op`, `op2`, `op3` (matched operating points, seeds 1-15),
`utrain`, `urban`, `urban2` (building-shadowing variant; detectors retrained on `utrain`), `sparse`,
`tworsu` and `epaf`. Concurrent campaigns need distinct `PPMD_PORT_BASE` values. The shell scripts in
`code/` record the order in which the campaigns were run.

## Data splits

* VeReMi: repetitions 0-2 for training, 3-4 for testing (split by run; no run, seed or attacker shared).
* Simulator: detector training seeds 101-103 (seed 103 validates the SPRT rates); evaluation seeds
  1-5 for S1 and the ablation, 1-3 for S2, and 1-15 for the matched operating-point comparison.
  Training and evaluation seeds use different SUMO demand files.

## Running one scenario in the Qtenv GUI

```bash
mkdir -p code/sim/ppmd/simulations/runs
python3 code/sim/run_campaign.py s1 --dry --filter s1_ELGS_a20_s1 | tail -n +2 \
    > code/sim/ppmd/simulations/runs/gui.ini                       # run file for S1, ELGS, 20% attackers, seed 1
python3 $VEINS_HOME/bin/veins_launchd -vv -p 10000 &                # SUMO launcher on the port in gui.ini
cd code/sim/ppmd/simulations/runs
../../src/ppmd -u Qtenv --image-path=$VEINS_HOME/images -f gui.ini -n ../../src:..:$VEINS_HOME/src/veins
```

Press F6 (fast run) to advance and F8 to stop. Double-click an RSU to open its submodules.

## Citation

If you use this code or data, please cite the article (details will be added on publication) and the deposit:

```bibtex
@misc{aldahlan2026elgsdata,
  author       = {Aldahlan, Bassma G. and Uzair, Muhammad},
  title        = {Code and data for "Epoch-Linkable Group Signatures for Privacy-Preserving Misbehavior Detection in Vehicular Ad Hoc Networks"},
  year         = {2026},
  publisher    = {figshare},
  doi          = {10.6084/m9.figshare.35308339}
}
```

## Contact

Muhammad Uzair, Department of Computer Science, COMSATS University Islamabad, Pakistan.
Email muhammaduzairr69@gmail.com, ORCID [0009-0002-4104-2680](https://orcid.org/0009-0002-4104-2680).

## License

Code: MIT License (see `LICENSE`). Data and scenario files: Creative Commons Attribution 4.0 International.
