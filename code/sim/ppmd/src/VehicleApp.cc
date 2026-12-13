#include "VehicleApp.h"
#include "Authority.h"

using namespace veins;
namespace ppmd {

Define_Module(VehicleApp);

void VehicleApp::initialize(int stage) {
    DemoBaseApplLayer::initialize(stage);
    if (stage != 0) return;
    scheme = parseScheme(par("scheme").stdstringValue());
    epochLen = par("epochLength"); pseudoPeriod = par("pseudonymPeriod");
    attackStart = par("attackStart"); beaconStart = par("beaconStart");
    digestBytes = par("digestFrameBytes"); certBytes = par("certFrameBytes"); certEvery = par("certEvery");
    bodyBytes = par("bodyBytes");
    pgX = par("areaX"); pgY = par("areaY"); endorseWait = par("endorseWait");
    nGhosts = par("ghosts"); attackRate = par("attackRate"); pool = par("pseudonymPool");
    vid = getParentModule()->getIndex();
    // the RNG stream of this module is seeded per run; the secret stands in for x_i
    secret = ((uint64_t)intuniform(0, INT32_MAX) << 32) ^ (uint64_t)intuniform(0, INT32_MAX) ^ ((uint64_t)vid << 20);
    pseudoPhase = uniform(0, pseudoPeriod);
    if (uniform(0, 1) < par("attackerFraction").doubleValue()) {
        cStringTokenizer tok(par("attackTypes").stringValue(), ",");
        std::vector<int> types = tok.asIntVector();
        attack = types[intuniform(0, types.size() - 1)];
    }
    constPos = Coord(uniform(0, pgX), uniform(0, pgY));
    stopAt = attackStart + uniform(0, 30);
    check_and_cast<Authority*>(getModuleByPath("<root>.authority"))->registerVehicle(vid, secret, pseudoPhase, attack);
    endorseLatency.setName("endorseLatency");
    sigEndLat = registerSignal("endorseLatency");
    beaconTimer = new cMessage("beacon");
    double first = std::max(simTime().dbl(), beaconStart) + uniform(0, beaconInterval.dbl());
    scheduleAt(first, beaconTimer);
}

uint64_t VehicleApp::linkFor(int slot) const {
    double t = simTime().dbl();
    switch (scheme) {
    case Scheme::ELGS: return epochTag(secret, (int64_t)std::floor(t / epochLen));
    case Scheme::PKI: return pseudonym(secret, (int64_t)std::floor((t + pseudoPhase) / pseudoPeriod), slot % pool);
    default: return mix64(secret ^ mix64(seq * 977 + slot + 1) ^ (uint64_t)(t * 1e6));  // unlinkable
    }
}

Coord VehicleApp::falsify(const Coord& p, Coord& spd) {
    switch (attack) {
    case 1: return constPos;                                             // constant position
    case 2: return Coord(p.x + offX, p.y + offY);                        // constant offset
    case 4: return Coord(uniform(0, pgX), uniform(0, pgY));              // random position
    case 8: return Coord(p.x + uniform(-rndOff, rndOff), p.y + uniform(-rndOff, rndOff));  // random offset
    case 16:                                                             // eventual stop
        if (simTime().dbl() < stopAt) return p;
        if (!stopped) { stopped = true; stopPos = p; }
        spd = Coord(0, 0); return stopPos;
    default: return p;
    }
}

void VehicleApp::handleSelfMsg(cMessage* msg) {
    if (msg != beaconTimer) { DemoBaseApplLayer::handleSelfMsg(msg); return; }
    Coord p = mobility->getPositionAt(simTime());
    Coord v = mobility->getHeading().toCoord() * mobility->getSpeed();
    bool active = attack != 0 && simTime().dbl() >= attackStart;
    // intermittent attacker: each beacon is falsified with probability attackRate (no draw when
    // the attacker is persistent, so that persistent runs keep their random-number streams)
    if (active && attackRate < 1.0 && uniform(0, 1) >= attackRate) active = false;
    if (active && attack != 32) {
        Coord rv = v; Coord rp = falsify(p, rv);
        sendBeacon(rp, rv, linkFor(0), false, attack == 16 ? stopped : true);
    } else {
        sendBeacon(p, v, linkFor(0), false, false);
    }
    if (active && attack == 32) {                       // Sybil: ghost vehicles beside the attacker
        double sp = v.length(); Coord dir = sp > 0.1 ? v / sp : Coord(1, 0);
        Coord lat(-dir.y, dir.x);
        for (int g = 1; g <= nGhosts; ++g) {
            Coord gp = p + dir * (ghostOff * g) + lat * (3.5 * g);
            sendBeacon(gp, v, linkFor(g), true, true);       // PKI: separate pseudonym per ghost; ELGS: same tag
        }
    }
    // expire beacons never endorsed
    for (auto it = pending.begin(); it != pending.end();)
        it = (simTime() - it->second.rcv > endorseWait) ? pending.erase(it) : std::next(it);
    scheduleAt(simTime() + beaconInterval + uniform(-0.005, 0.005), beaconTimer);
}

void VehicleApp::sendBeacon(const Coord& pos, const Coord& spd, uint64_t link, bool ghost, bool falseContent) {
    auto* b = new Beacon("beacon");
    populateWSM(b);
    // ghosts leave a few ms after the real beacon, as a single radio must serialize them
    double delay = ghost ? uniform(0.001, 0.02) : 0.0;
    b->setClaimedPos(pos); b->setClaimedSpeed(spd); b->setGenTime(simTime() + delay);
    b->setLinkId(link); b->setEpoch((int)std::floor(simTime().dbl() / epochLen));
    b->setDigest(mix64(secret + 0x1000003ULL * (++seq)));
    b->setGtVehicle(vid); b->setGtAttack(attack);
    // label = the beacon's content is falsified (ghosts; eventual stop only once stopped)
    b->setGtFalse(falseContent);
    b->setGtGhost(ghost);
    // the first beacon under a new handle and every certEvery-th one carry the full certificate
    // (GS has no certificate: both sizes are the group signature)
    bool cert = (sentUnder[link]++ % certEvery) == 0;
    b->setCertAttached(cert);
    b->setByteLength(bodyBytes + (cert ? certBytes : digestBytes));
    b->setUserPriority(beaconUserPriority);
    ++txBeacons;
    if (ghost) sendDelayedDown(b, delay); else sendDown(b);
}

void VehicleApp::onWSM(BaseFrame1609_4* wsm) {
    if (auto* b = dynamic_cast<Beacon*>(wsm)) {
        if (b->getGenTime().dbl() < attackStart) return;           // count only the measured window
        // truthful beacons of attackers count neither as benign nor as falsified
        if (!b->getGtFalse() && b->getGtAttack() != 0) return;
        if (b->getGtFalse()) ++rxFalse; else ++rxBenign;
        double dist = (b->getClaimedPos() - mobility->getPositionAt(simTime())).length();
        int bin = dist < 150 ? 0 : dist < 300 ? 1 : dist < 500 ? 2 : 3;
        if (!b->getGtFalse()) ++rxBin[bin];
        pending[b->getDigest()] = Pending{simTime(), b->getGtFalse(), bin};
    } else if (auto* e = dynamic_cast<Endorsement*>(wsm)) {
        ++rxEndorse;
        for (size_t k = 0; k < e->getDigestsArraySize(); ++k) {
            ++rxEndorseDigests;
            auto it = pending.find(e->getDigests(k));
            if (it == pending.end()) continue;
            double lat = (simTime() - it->second.rcv).dbl();
            if (it->second.isFalse) ++okFalse; else { ++okBenign; ++okBin[it->second.bin]; endorseLatency.collect(lat); emit(sigEndLat, lat); }
            pending.erase(it);
        }
    }
}

void VehicleApp::finish() {
    DemoBaseApplLayer::finish();
    recordScalar("attack", attack);
    recordScalar("txBeacons", txBeacons);
    recordScalar("rxBenign", rxBenign); recordScalar("rxFalse", rxFalse);
    recordScalar("endorsedBenign", okBenign); recordScalar("endorsedFalse", okFalse);
    recordScalar("rxEndorse", rxEndorse); recordScalar("rxEndorseDigests", rxEndorseDigests);
    endorseLatency.recordAs("endorseLatency");
    for (int k = 0; k < NBIN; ++k) {
        recordScalar(("rxBenignBin" + std::to_string(k)).c_str(), rxBin[k]);
        recordScalar(("endorsedBenignBin" + std::to_string(k)).c_str(), okBin[k]);
    }
    cancelAndDelete(beaconTimer); beaconTimer = nullptr;
}

} // namespace ppmd
