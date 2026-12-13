#!/usr/bin/env python3
"""Campaign driver: writes one ini per run (include base.ini) and executes the
runs in parallel, each worker with its own veins_launchd/TraCI port.

usage: run_campaign.py <campaign> [--jobs N] [--dry]
campaigns: smoke, train, s1, s2
"""
import argparse, itertools, json, os, subprocess, sys, time, socket
import numpy as np
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(HERE, "ppmd", "simulations")
BIN = os.path.join(HERE, "ppmd", "src", "ppmd")
OPP = os.environ.get("OMNETPP_ROOT", os.path.expanduser("~/omnetpp-6.0.3"))
VEINS = os.environ.get("VEINS_HOME", os.path.join(OPP, "VNDN", "veins"))
BENCH = os.path.join(HERE, "..", "..", "data", "crypto_bench.json")

# security bytes per beacon (digest-mode frame, certificate-bearing frame), from the IEEE 1609.2
# / SAE J2945/1 model: 28-byte 1609.2 wrapper, 64-byte ECDSA P-256 signature, 8-byte HashedId8
# digest, full certificate on every fifth beacon; a 1609.2 pseudonym certificate is 105 bytes of
# fields plus a 65-byte key. ELGS adds a 4-byte epoch and carries its 453-byte epoch certificate
# (epoch, 65-byte key, 384-byte ELGS signature). GS signs every beacon with BBS04 (336 bytes).
SEC_BYTES = {"PKI": (100, 262), "GS": (364, 364), "ELGS": (104, 549)}
# urban-propagation variant: building blocks (make_buildings.py) with Sommer et al.'s obstacle model
URBAN = ['*.obstacles.obstacles = xmldoc("../buildings.xml")',
         '*.**.nic.phy80211p.analogueModels = xmldoc("../config_urban.xml")']


def costs():
    d = json.load(open(BENCH))
    m = lambda k: d[k]["median"]
    return {
        # IEEE 1609.2 pseudonym: one ECDSA verify per beacon plus a certificate
        # verify on one beacon in five (certificate attached at 1 Hz of 5 Hz)
        # per-beacon verification, and per certificate the RSU has not seen yet
        "PKI": m("ecdsa_verify"), "PKI_cert": m("ecdsa_verify"),
        "GS": m("bbs_verify"), "GS_cert": 0.0,
        "ELGS": m("ecdsa_verify"), "ELGS_cert": m("epoch_cert_verify"),
        "pairing": m("pairing"),
        "sign": m("ecdsa_sign"),
        "cf": m("cf_lookup_100000"),
        "cf_fpr": d["cf_fpr_100000"]["median"],
    }


def run_ini(name, p, c, resdir):
    lines = ["[General]",
             f'result-dir = "{resdir}"',
             f'seed-set = {p["seed"] * 1000 + p.get("rep", 0)}',
             f'*.manager.launchConfig = xmldoc("../../../sumo/jubail_{p["density"]}_s{p["seed"]}.launchd.xml")',
             f'*.manager.port = {p["port"]}']
    sch = p["scheme"]
    for who in ("node[*].appl", "rsu[*].appl", "authority"):
        lines.append(f'*.{who}.scheme = "{sch}"')
    lines += [
        f'*.node[*].appl.epochLength = {p["epoch"]}s', f'*.authority.epochLength = {p["epoch"]}s',
        f'*.node[*].appl.attackerFraction = {p["afrac"]}',
        f'*.node[*].appl.attackTypes = "{p.get("attacks", "1,2,4,8,16,32")}"',
        f'*.node[*].appl.digestFrameBytes = {p.get("secbytes", SEC_BYTES[sch])[0]}B',
        f'*.node[*].appl.certFrameBytes = {p.get("secbytes", SEC_BYTES[sch])[1]}B',
        f'*.rsu[*].appl.epochLength = {p["epoch"]}s',
        f'*.rsu[*].appl.verifyCost = {p.get("vcost", c[sch]):.3f}us',
        f'*.rsu[*].appl.certVerifyCost = {p.get("ccost", c[sch + "_cert"]):.3f}us',
        f'*.rsu[*].appl.pairingCost = {c["pairing"]:.3f}us',
        f'*.rsu[*].appl.signCost = {c["sign"]:.3f}us',
        f'*.rsu[*].appl.cfLookupCost = {c["cf"]:.3f}us',
        f'*.rsu[*].appl.cfFpr = {c["cf_fpr"]}',
        f'*.rsu[*].appl.cores = {p["cores"]}',
        f'*.authority.eventFile = "{resdir}/{name}.events.csv"',
        f'output-scalar-file = "{resdir}/{name}.sca"',
    ]
    if p.get("m"):
        lines += [f'*.rsu[*].appl.modelFile = "{p["m"]["file"]}"',
                  f'*.rsu[*].appl.tau = {p["m"]["tau"]}',
                  f'*.rsu[*].appl.tauEvid = {p["m"]["tau_evid"]}', f'*.rsu[*].appl.tauEvidStat = {p["m"]["tau_evid_stat"]}',
                  f'*.rsu[*].appl.sprtTpr = {p["m"]["tpr"]}', f'*.rsu[*].appl.sprtFpr = {p["m"]["fpr"]}',
                  f'*.rsu[*].appl.sprtTprStat = {p["m"]["tpr_stat"]}', f'*.rsu[*].appl.sprtFprStat = {p["m"]["fpr_stat"]}',
                  f'*.rsu[*].appl.sprtAlpha = {p["m"]["alpha"]}',
                  f'*.rsu[*].appl.detectCost = {p["m"]["cost_us"]}us']
    if p.get("log"):
        lines += ["*.rsu[*].appl.logFeatures = true",
                  f'*.rsu[*].appl.featureFile = "{resdir}/{name}.rsu" + string(parentIndex()) + ".features.csv"']
    lines += p.get("extra", [])
    if p.get("simtime"):
        lines.append(f'sim-time-limit = {p["simtime"]}s')
    # run-specific keys first: in an ini file the first matching line wins
    lines.append("include ../base.ini")
    return "\n".join(lines) + "\n"


def rsu_lines(n):
    """RSU count and positions (intersections on a grid); overrides base.ini."""
    f = os.path.join(HERE, "sumo", "rsu_positions.txt" if n == 6 else f"rsu_positions{n}.txt")
    pts = [l.split() for l in open(f) if l.strip()]
    out = [f"*.numRsu = {len(pts)}"]
    for i, (x, y) in enumerate(pts):
        out += [f"*.rsu[{i}].mobility.x = {x}", f"*.rsu[{i}].mobility.y = {y}"]
    return out


def free_port(base):
    for port in range(base, base + 200):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port")


def execute(name, p, c, resdir):
    if os.path.exists(os.path.join(resdir, name + ".done")):
        return name, 0, 0.0
    os.makedirs(os.path.join(SIM, "runs"), exist_ok=True)
    ini = os.path.join(SIM, "runs", name + ".ini")
    open(ini, "w").write(run_ini(name, p, c, resdir))
    env = dict(os.environ)
    env["PATH"] = f"{OPP}/bin:" + env["PATH"]
    env["LD_LIBRARY_PATH"] = f"{OPP}/lib:{VEINS}/src:" + env.get("LD_LIBRARY_PATH", "")
    log = open(os.path.join(resdir, name + ".log"), "w")
    ld = subprocess.Popen([sys.executable, f"{VEINS}/bin/veins_launchd", "-vv", "-p", str(p["port"]),
                           "-c", "sumo", "-L", os.path.join(resdir, name + ".launchd.log")], stdout=log, stderr=subprocess.STDOUT, env=env)
    time.sleep(1.0)
    t0 = time.time()
    rc = subprocess.call([BIN, "-u", "Cmdenv", "-f", ini, "-n",
                          f"{HERE}/ppmd/src:{SIM}:{VEINS}/src/veins"],
                         cwd=os.path.join(SIM, "runs"), stdout=log, stderr=subprocess.STDOUT, env=env)
    ld.terminate(); ld.wait()
    if rc == 0:
        open(os.path.join(resdir, name + ".done"), "w").write(f"{time.time() - t0:.1f}\n")
    return name, rc, time.time() - t0


def campaign(kind):
    runs = []
    base = dict(density="med", epoch=30, afrac=0.2, cores=4)
    if kind == "smoke":
        runs.append(("smoke", dict(base, scheme="ELGS", seed=101, log=True, simtime=200)))
    elif kind == "design":
        for nr, pv, pr in ((6, 100, 100), (12, 20, 100), (12, 100, 100)):
            runs.append((f"design_r{nr}_v{pv}_r{pr}", dict(base, scheme="ELGS", seed=101, simtime=260,
                         extra=rsu_lines(nr) + [f"*.node[*].nic.mac1609_4.txPower = {pv}mW",
                                                f"*.rsu[*].nic.mac1609_4.txPower = {pr}mW"])))
    elif kind in ("op", "op2", "op3"):
        # operating curves at attacker probability 0.2, so that schemes can be compared at equal
        # realized honest openings. op: one setting per distinct rule (seeds 1-5; the calibrated one
        # is run by S1). op2: seeds 6-15 at the calibrated and at the stricter gate of each scheme.
        sys.path.insert(0, os.path.join(HERE, "..", "ml")); import grids
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        tagof = lambda key, v: f"a{int(round(-np.log10(v)))}" if key == "alpha" else f"t{int(round(v * 1000))}"
        for sch in ("ELGS", "PKI", "GS"):
            key = "tau_evid" if sch == "GS" else "alpha"; cal = mdl[sch][key]
            vals = ([v for v in grids.curve(sch, mdl[sch]) if v != cal] if kind == "op" else
                    [cal, grids.stricter(sch, mdl[sch])] if kind == "op2" else [grids.stricter(sch, mdl[sch])])
            # op3: the stricter gate at seeds 1-5, where the curve of op did not contain it (PKI)
            seeds = (1, 2, 3, 4, 5) if kind in ("op", "op3") else range(6, 16)
            for val in dict.fromkeys(vals):
                m = dict(mdl[sch]); m[key] = val
                if key == "tau_evid": m["tau_evid_stat"] = max(val, 0.9)
                for s_ in seeds:
                    runs.append((f"op_{sch}-{tagof(key, val)}_a20_s{s_}", dict(base, scheme=sch, seed=s_, m=m)))
    elif kind == "utrain":
        # urban-propagation variant: building shadowing; detectors retrained on these runs
        for sch, s in itertools.product(("PKI", "GS", "ELGS"), (101, 102, 103)):
            runs.append((f"utrain_{sch}_s{s}", dict(base, scheme=sch, seed=s, log=True, extra=URBAN)))
    elif kind in ("urban", "urban2"):
        # urban variant at attacker probability 0.2: calibrated gate and the next stricter grid
        # setting per scheme (urban: seeds 1-5, urban2: seeds 6-10)
        sys.path.insert(0, os.path.join(HERE, "..", "ml")); import grids
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_urban.json")))
        seeds = (1, 2, 3, 4, 5) if kind == "urban" else (6, 7, 8, 9, 10)
        for sch in ("PKI", "GS", "ELGS"):
            key = "tau_evid" if sch == "GS" else "alpha"
            strict = dict(mdl[sch]); strict[key] = grids.stricter(sch, mdl[sch])
            if key == "tau_evid": strict["tau_evid_stat"] = max(strict["tau_evid"], 0.9)
            for s in seeds:
                runs.append((f"urban_{sch}_a20_s{s}", dict(base, scheme=sch, seed=s, m=mdl[sch], extra=URBAN)))
                runs.append((f"urban_{sch}-strict_a20_s{s}", dict(base, scheme=sch, seed=s, m=strict, extra=URBAN)))
        for s in seeds:
            runs.append((f"urban_ELGS-noMBD_a20_s{s}", dict(base, scheme="ELGS", seed=s, extra=URBAN)))
    elif kind == "abl":
        # one-factor ablation of the two-tier gate (same scheme, seeds, attackers as S1 ELGS a20)
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for s in (1, 2, 3, 4, 5):
            runs.append((f"abl_ELGS-1tier_a20_s{s}", dict(base, scheme="ELGS", seed=s, m=mdl["ELGS1"])))
    elif kind in ("trainepaf", "epaf"):
        # revision (reviewer 2 comment 1): re-implementation of EPAF (Zhao et al., Future Internet
        # 2026) in the same harness. Every packet carries {sigma, F, E, PID, R, DeltaT, T_RL, ts}:
        # 168 B by the authors' count plus a 4-byte DeltaT; one pseudonym per validity period
        # (5 min, the authors' illustrative lifetime), linkable by every verifier within it, used
        # alone (no parallel pseudonyms); batch verification at about one EC scalar multiplication
        # per packet (half an ECDSA verification); no detector or report threshold is specified, so
        # the RSU reports on the first evidence alarm of our detector, trained on EPAF runs and
        # calibrated by the 1% rule; revocation takes effect at once (best case: in EPAF it waits
        # for the next key-update period).
        epaf = dict(scheme="PKI", secbytes=(172, 172), vcost=costs()["PKI"] / 2, ccost=0.0,
                    extra=['*.node[*].appl.pseudonymPeriod = 300s', '*.authority.pseudonymPeriod = 300s',
                           '*.node[*].appl.pseudonymPool = 1', '*.node[*].appl.certEvery = 1'])
        if kind == "trainepaf":
            for s in (101, 102, 103):
                runs.append((f"train_EPAF_s{s}", dict(base, seed=s, log=True, **epaf)))
        else:
            sys.path.insert(0, os.path.join(HERE, "..", "ml")); import grids
            mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_epaf.json")))["EPAF"]
            strict = dict(mdl); strict["tau_evid"] = grids.stricter("GS", mdl); strict["tau_evid_stat"] = max(strict["tau_evid"], 0.9)
            for tag, m in (("", mdl), ("-strict", strict)):
                for s in range(1, 16):
                    e = dict(epaf); e["extra"] = epaf["extra"] + ['*.rsu[*].appl.reportRule = "first"']
                    runs.append((f"epaf_EPAF{tag}_a20_s{s}", dict(base, seed=s, m=m, **e)))
    elif kind == "first":
        # revision: the open-on-first-evidence-alarm rule over evidence thresholds for every scheme, so
        # that schemes are compared under one gate family (GS uses this rule already: op campaign)
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        epm = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_epaf.json")))["EPAF"]
        epaf_extra = ['*.node[*].appl.pseudonymPeriod = 300s', '*.authority.pseudonymPeriod = 300s',
                      '*.node[*].appl.pseudonymPool = 1', '*.node[*].appl.certEvery = 1']
        grid = {"ELGS": (0.8, 0.95), "PKI": (0.8, 0.9, 0.95), "EPAF": (0.9, 0.95)}
        for sch, tes in grid.items():
            for te in tes:
                m = dict(epm if sch == "EPAF" else mdl[sch]); m["tau_evid"] = te; m["tau_evid_stat"] = max(te, 0.9)
                for s in (1, 2, 3, 4, 5):
                    kw = dict(base, seed=s, m=m)
                    if sch == "EPAF":
                        kw.update(scheme="PKI", secbytes=(172, 172), vcost=costs()["PKI"] / 2, ccost=0.0,
                                  extra=epaf_extra + ['*.rsu[*].appl.reportRule = "first"'])
                    else:
                        kw.update(scheme=sch, extra=['*.rsu[*].appl.reportRule = "first"'])
                    runs.append((f"first_{sch}-t{int(round(te * 1000))}_a20_s{s}", kw))
    elif kind == "tworsu":
        # revision (reviewer 3 comment 4): the LTA opens a vehicle only after reports from two
        # different RSUs; deployed gate and the loosest one (one alarm), seeds 1-5
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for sch in ("ELGS", "PKI"):
            for alpha in (1e-3, mdl[sch]["alpha"]):
                m = dict(mdl[sch]); m["alpha"] = alpha
                for s in (1, 2, 3, 4, 5):
                    runs.append((f"tworsu_{sch}-a{int(round(-np.log10(alpha)))}_a20_s{s}",
                                 dict(base, scheme=sch, seed=s, m=m, extra=["*.authority.minReportRsus = 2"])))
    elif kind == "inter2":
        # revision: intermittent attackers under the first-alarm gate (tau_e = 0.9) for ELGS and PKI,
        # so that the comparison does not depend on PKI's four-alarm SPRT gate
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for sch, rho, s in itertools.product(("ELGS", "PKI"), (0.1, 0.05), (1, 2, 3, 4, 5)):
            m = dict(mdl[sch]); m["tau_evid"] = 0.9; m["tau_evid_stat"] = 0.9
            runs.append((f"inter_{sch}-t900_r{int(rho * 100)}_a20_s{s}",
                         dict(base, scheme=sch, seed=s, m=m, extra=[f"*.node[*].appl.attackRate = {rho}", '*.rsu[*].appl.reportRule = "first"'])))
    elif kind == "rev2":
        # revision, second internal review:
        # (a) held-out check of the operating-curve comparison: for each scheme the gate with the lowest
        #     exposure among settings opening <= 0.5% of honest vehicles on seeds 1-5 is rerun on seeds 6-15
        # (b) building shadowing with the first-alarm gate (tau_e = 0.9), seeds 1-10
        # (c) PKI with 30 s pseudonyms (equal to the ELGS epoch), calibrated SPRT and first-alarm gates
        # (d) control: attackers that never falsify (attackRate = 0), ELGS calibrated
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        mdu = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_urban.json")))
        epm = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_epaf.json")))["EPAF"]
        first = '*.rsu[*].appl.reportRule = "first"'
        def gate(m, te):
            m = dict(m); m["tau_evid"] = te; m["tau_evid_stat"] = max(te, 0.9); return m
        epx = ['*.node[*].appl.pseudonymPeriod = 300s', '*.authority.pseudonymPeriod = 300s',
               '*.node[*].appl.pseudonymPool = 1', '*.node[*].appl.certEvery = 1']
        for s in range(6, 16):
            runs.append((f"heldout_ELGS-t900_a20_s{s}", dict(base, scheme="ELGS", seed=s, m=gate(mdl["ELGS"], 0.9), extra=[first])))
            runs.append((f"heldout_PKI-t900_a20_s{s}", dict(base, scheme="PKI", seed=s, m=gate(mdl["PKI"], 0.9), extra=[first])))
            runs.append((f"heldout_GS-t990_a20_s{s}", dict(base, scheme="GS", seed=s, m=gate(mdl["GS"], 0.99))))
            runs.append((f"heldout_EPAF-t900_a20_s{s}", dict(base, scheme="PKI", seed=s, m=gate(epm, 0.9), secbytes=(172, 172),
                         vcost=costs()["PKI"] / 2, ccost=0.0, extra=epx + [first])))
        for sch in ("ELGS", "PKI"):
            for s in range(1, 11):
                runs.append((f"urbfirst_{sch}-t900_a20_s{s}", dict(base, scheme=sch, seed=s, m=gate(mdu[sch], 0.9), extra=URBAN + [first])))
        p30 = ['*.node[*].appl.pseudonymPeriod = 30s', '*.authority.pseudonymPeriod = 30s']
        for s in range(1, 6):
            runs.append((f"pki30_PKI_a20_s{s}", dict(base, scheme="PKI", seed=s, m=mdl["PKI"], extra=p30)))
            runs.append((f"pki30_PKI-t900_a20_s{s}", dict(base, scheme="PKI", seed=s, m=gate(mdl["PKI"], 0.9), extra=p30 + [first])))
            runs.append((f"rho0_ELGS_a20_s{s}", dict(base, scheme="ELGS", seed=s, m=mdl["ELGS"], extra=["*.node[*].appl.attackRate = 0"])))
    elif kind == "regress":
        # revision: the rebuilt binary with default switches must reproduce S1 exactly
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for sch in ("ELGS", "GS", "PKI"):
            runs.append((f"s1_{sch}_a20_s1", dict(base, scheme=sch, seed=1, m=mdl[sch])))
    elif kind == "abl2":
        # revision (reviewer 1, comments 2-3): one module removed at a time, ELGS at attacker
        # probability 0.2, seeds 1-5 (same traffic and attackers as S1); each variant calibrated
        # by the same 1% rule (code/ml/calibrate_ablations.py)
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        abl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector_abl.json")))
        variants = [("noCtx", abl["ELGSnoCtx"], ["*.rsu[*].appl.contextStratified = false"]),
                    ("noSPRT", abl["ELGSfirst"], ['*.rsu[*].appl.reportRule = "first"']),
                    ("noHist", abl["ELGSnoHist"], ["*.rsu[*].appl.useHistory = false"]),
                    ("perSig", mdl["ELGS"], ["*.rsu[*].appl.chunkMax = 1", "*.rsu[*].appl.signPerChunk = true"])]
        for tag, m, extra in variants:
            for s in (1, 2, 3, 4, 5):
                runs.append((f"abl_ELGS-{tag}_a20_s{s}", dict(base, scheme="ELGS", seed=s, m=m, extra=extra)))
    elif kind == "inter":
        # revision (reviewer 1 comment 4, reviewer 3 comment 5): intermittent attackers that falsify
        # each beacon with probability rho; every scheme at its calibrated gate, seeds 1-5
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for sch, rho, s in itertools.product(("ELGS", "PKI", "GS"), (0.2, 0.1, 0.05), (1, 2, 3, 4, 5)):
            runs.append((f"inter_{sch}_r{int(rho * 100)}_a20_s{s}",
                         dict(base, scheme=sch, seed=s, m=mdl[sch], extra=[f"*.node[*].appl.attackRate = {rho}"])))
    elif kind == "prop":
        # revision (reviewer 2 comment 5): revocation propagation delay from the LTA to the RSUs
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for d, s in itertools.product((0.5, 2.0, 5.0), (1, 2, 3, 4, 5)):
            runs.append((f"prop_ELGS-d{int(d * 1000)}_a20_s{s}",
                         dict(base, scheme="ELGS", seed=s, m=mdl["ELGS"], extra=[f"*.authority.pushDelay = {d}s"])))
    elif kind == "logeval":
        # revision (reviewer 3 comments 3-5): S1 at attacker probability 0.2 with feature logging, for
        # offline replays of alternative gates; identical inputs to s1_*_a20_s1..5, no revocation
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        for sch, s in itertools.product(("ELGS", "PKI"), (1, 2, 3, 4, 5)):
            # openings are logged but nothing is revoked, so every report of every gate can be replayed
            runs.append((f"logeval_{sch}_a20_s{s}", dict(base, scheme=sch, seed=s, m=mdl[sch], log=True,
                                                          extra=["*.authority.revokeEnabled = false"])))
    elif kind == "sparse":
        # S1 road network with a sparse deployment: 6 RSUs, 20 mW radios (logging only)
        for s in (101, 102, 103):
            runs.append((f"sparse_ELGS_s{s}", dict(base, scheme="ELGS", seed=s, log=True,
                         extra=rsu_lines(6) + ["*.**.nic.mac1609_4.txPower = 20mW"])))
    elif kind == "train":
        # each scheme's detector is trained on that scheme's own runs (seeds 101-103)
        for sch, s in itertools.product(("PKI", "GS", "ELGS"), (101, 102, 103)):
            runs.append((f"train_{sch}_s{s}", dict(base, scheme=sch, seed=s, log=True)))
    elif kind.startswith("s1"):
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        pick = lambda sch: mdl[sch]
        for sch, s, af in itertools.product(("PKI", "GS", "ELGS"), (1, 2, 3, 4, 5), (0.1, 0.2, 0.3)):
            runs.append((f"s1_{sch}_a{int(af*100)}_s{s}", dict(base, scheme=sch, seed=s, afrac=af, m=pick(sch))))
        for L, s in itertools.product((5, 10, 60, 120), (1, 2, 3, 4, 5)):
            runs.append((f"s1_ELGS-L{L}_a20_s{s}", dict(base, scheme="ELGS", epoch=L, seed=s, m=pick("ELGS"))))
        for s in (1, 2, 3, 4, 5):   # control: same attacks, no detector (every verified beacon endorsed)
            runs.append((f"s1_ELGS-noMBD_a20_s{s}", dict(base, scheme="ELGS", seed=s)))
        for s in (1, 2, 3, 4, 5):   # control: PKI with ELGS-sized beacons (isolates frame length)
            runs.append((f"s1_PKI-pad_a20_s{s}", dict(base, scheme="PKI", seed=s, secbytes=SEC_BYTES["ELGS"], m=pick("PKI"))))
    elif kind == "s2":
        mdl = json.load(open(os.path.join(HERE, "..", "..", "data", "sim_detector.json")))
        pick = lambda sch: mdl[sch]
        for sch, dens, cores, s in itertools.product(("PKI", "GS", "ELGS"), ("low", "med", "high"), (1, 4), (1, 2, 3)):
            runs.append((f"s2_{sch}_{dens}_c{cores}_s{s}", dict(base, scheme=sch, density=dens, cores=cores, seed=s,
                         afrac=0.1, m=pick(sch))))
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campaign"); ap.add_argument("--jobs", type=int, default=8); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--filter", default="")
    a = ap.parse_args()
    resdir = os.path.join(HERE, "results", {"op2": "op", "op3": "op", "urban2": "urban", "trainepaf": "train", "inter2": "inter"}.get(a.campaign, a.campaign.split("_")[0]))
    os.makedirs(resdir, exist_ok=True)
    c = costs()
    runs = [r for r in campaign(a.campaign) if a.filter in r[0]]
    for i, (n, p) in enumerate(runs):
        p["port"] = int(os.environ.get("PPMD_PORT_BASE", 10000)) + 10 * i   # distinct base for concurrent campaigns
    print(f"{len(runs)} runs -> {resdir}", flush=True)
    if a.dry:
        print(run_ini(runs[0][0], runs[0][1], c, resdir)); return
    with ThreadPoolExecutor(a.jobs) as ex:
        for n, rc, dt in ex.map(lambda r: execute(r[0], r[1], c, resdir), runs):
            print(f"{n} rc={rc} {dt:.0f}s", flush=True)


if __name__ == "__main__":
    main()
