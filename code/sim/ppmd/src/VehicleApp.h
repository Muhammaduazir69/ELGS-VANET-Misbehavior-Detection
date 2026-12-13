#pragma once
#include <unordered_map>
#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"
#include "PpmdCommon.h"
#include "PpmdMessages_m.h"

namespace ppmd {

// Vehicle: signs and broadcasts beacons, optionally falsifies them, and accepts
// a directly received beacon once an RSU endorsement lists its digest.
class VehicleApp : public veins::DemoBaseApplLayer {
public:
    void initialize(int stage) override;
    void finish() override;
protected:
    void handleSelfMsg(cMessage* msg) override;
    void onWSM(veins::BaseFrame1609_4* wsm) override;
    void sendBeacon(const veins::Coord& pos, const veins::Coord& spd, uint64_t link, bool ghost, bool falseContent);
    uint64_t linkFor(int slot) const;
    veins::Coord falsify(const veins::Coord& truePos, veins::Coord& spd);

    Scheme scheme;
    cMessage* beaconTimer = nullptr;
    uint64_t secret = 0;
    int vid = -1, attack = 0, nGhosts = 0;
    double epochLen = 30, pseudoPeriod = 60, pseudoPhase = 0, attackStart = 0, beaconStart = 0;
    int digestBytes = 0, certBytes = 0, certEvery = 5, bodyBytes = 0;
    std::unordered_map<uint64_t, long> sentUnder;      // beacons sent under each handle
    veins::Coord constPos, stopPos; bool stopped = false; double stopAt = 0;
    double pgX = 0, pgY = 0, offX = 250, offY = -150, rndOff = 300, ghostOff = 25;
    uint64_t seq = 0;
    double attackRate = 1.0;
    int pool = 3;

    struct Pending { simtime_t rcv; bool isFalse; int bin; };
    static constexpr int NBIN = 4;              // sender distance: <150, <300, <500, >=500 m
    long rxBin[NBIN] = {0, 0, 0, 0}, okBin[NBIN] = {0, 0, 0, 0};
    std::unordered_map<uint64_t, Pending> pending;     // digest -> reception
    double endorseWait = 1.0;
    // counters
    long rxBenign = 0, rxFalse = 0, okBenign = 0, okFalse = 0, rxEndorse = 0, rxEndorseDigests = 0, txBeacons = 0;
    cHistogram endorseLatency;
    simsignal_t sigEndLat;
};

} // namespace ppmd
