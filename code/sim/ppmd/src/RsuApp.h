#pragma once
#include <deque>
#include <unordered_map>
#include <unordered_set>
#include <cstdio>
#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"
#include "PpmdCommon.h"
#include "PpmdMessages_m.h"

namespace ppmd {

class Authority;

// RSU: freshness and revocation check, signature verification on a k-core
// server, identity-free detection over link-scoped history, sequential
// evidence test per link identifier, and Merkle-batched endorsement.
class RsuApp : public veins::DemoBaseApplLayer {
public:
    void initialize(int stage) override;
    void finish() override;
    void addRevocation(const std::vector<std::pair<uint64_t, double>>& links, int vid);
protected:
    void handleSelfMsg(cMessage* msg) override;
    void onWSM(veins::BaseFrame1609_4* wsm) override;
    void process(Beacon* b, double rssi);
    void flushBatch();
    double revocationCost() const;

    Scheme scheme;
    Authority* auth = nullptr;
    RandomForest rf;
    int cores = 1, chunkMax = 180, sigBytes = 71;
    double certVerifyCost = 0, certCacheTime = 150;
    std::unordered_map<uint64_t, double> certCache;     // handle -> time its certificate was last seen
    long certVerifies = 0, dropNoCert[3] = {0, 0, 0};
    double verifyCost = 0, detectCost = 0, pairingCost = 0, cfLookupCost = 0, signCost = 0;
    double tauEvid[2] = {0.7, 0.9};
    double freshness = 0.5, maxQueue = 0.5, tau = 0.5, cfFpr = 0, batchInterval = 0.1, attackStart = 0;
    double llrAlarm[2] = {0, 0}, llrQuiet[2] = {0, 0}, llrUpper = 0, llrLower = 0;
    bool logFeatures = false, ctxStrat = true, useHistory = true, reportFirst = false, signPerChunk = false;
    FILE* featLog = nullptr;
    FILE* rxLog = nullptr;   // every physical reception (coverage-gap study)
    std::vector<double> coreFree;
    cMessage* batchTimer = nullptr;
    std::vector<uint64_t> batch;
    int batchId = 0;
    std::unordered_map<uint64_t, LinkState> hist;
    std::unordered_map<uint64_t, double> llr;
    std::unordered_set<uint64_t> reported, revokedLinks;
    std::unordered_set<int> revokedVehicles;
    std::unordered_map<uint64_t, double> revokedExpiry;     // tag -> time after which it is deleted
    long maxFilter = 0, maxChunks = 0;
    double epochLen = 30;     // GS: outcome of the linear (VLR-style) check
    double busy = 0;
    long rx[3] = {0, 0, 0}, alarms[3] = {0, 0, 0}, evidence[3] = {0, 0, 0}, accepted[3] = {0, 0, 0}, dropRevoked[3] = {0, 0, 0}, dropStale[3] = {0, 0, 0},
         falseRevocationHits = 0, reports = 0, endorseFrames = 0, endorseBytes = 0;
    cHistogram queueDelay, serviceTime;
};

} // namespace ppmd
