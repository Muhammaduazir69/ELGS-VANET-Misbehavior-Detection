#pragma once
#include <omnetpp.h>
#include <map>
#include <set>
#include <unordered_map>
#include <cstdio>
#include "PpmdCommon.h"

namespace ppmd {

class RsuApp;

// Local trusted authority: holds the registration records (member secrets),
// opens reported signatures, revokes, and pushes revocation entries to RSUs.
class Authority : public omnetpp::cSimpleModule {
public:
    struct Member { uint64_t secret; double phase; int attack; double reg = 0, opened = -1, revoked = -1; };
    void registerVehicle(int vid, uint64_t secret, double phase, int attack);
    void registerRsu(RsuApp* r) { rsus.push_back(r); }
    // A report from an RSU: a link identifier crossed the evidence threshold
    // (ELGS, PKI) or a single alarmed signature must be opened (GS).
    void report(int rsu, int vid, uint64_t linkId);
    std::vector<std::pair<uint64_t, double>> futureLinks(int vid, double from, double to) const;
    Scheme scheme;
protected:
    void initialize() override;
    void handleMessage(omnetpp::cMessage* msg) override;
    void finish() override;
    void revoke(int vid);
    std::unordered_map<int, Member> members;
    std::vector<RsuApp*> rsus;
    std::set<int> revoked, openedBenign, openedAttacker;
    std::map<int, std::vector<double>> openTimes;
    long openings = 0, openingsBenign = 0;
    double backhaul = 0.02, pushDelay = 0.05, epochLen = 30, pseudoPeriod = 60, simEnd = 450, gsWindow = 10;
    bool revokeEnabled = true;
    int minReportRsus = 1;
    std::map<int, std::set<int>> reportRsus;
    int gsOpenThreshold = 3, ghosts = 2;
    double horizon = 60, refreshPeriod = 15;
    omnetpp::cMessage* refresh = nullptr;
    FILE* log = nullptr;
};

} // namespace ppmd
