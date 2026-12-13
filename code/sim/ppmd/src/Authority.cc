#include "Authority.h"
#include "RsuApp.h"

using namespace omnetpp;
namespace ppmd {

Define_Module(Authority);

namespace {
struct Push { std::vector<std::pair<uint64_t, double>> links; int vid; };
}

void Authority::initialize() {
    scheme = parseScheme(par("scheme").stdstringValue());
    backhaul = par("backhaulDelay"); pushDelay = par("pushDelay");
    epochLen = par("epochLength"); pseudoPeriod = par("pseudonymPeriod");
    simEnd = par("horizon"); gsOpenThreshold = par("gsOpenThreshold"); gsWindow = par("gsWindow"); revokeEnabled = par("revokeEnabled"); minReportRsus = par("minReportRsus");
    ghosts = par("ghosts");
    // window pushed ahead: the current and next epoch (or pseudonym period), refreshed often
    // enough that the next window is always in place before it starts
    double period = scheme == Scheme::PKI ? pseudoPeriod : epochLen;
    horizon = 2 * period; refreshPeriod = period / 2;
    refresh = new cMessage("refresh"); scheduleAt(simTime() + refreshPeriod, refresh);
    std::string fn = par("eventFile").stdstringValue();
    if (!fn.empty()) {
        log = fopen(fn.c_str(), "w");
        if (log) fprintf(log, "event,t,vehicle,attack,rsu\n");
    }
}

void Authority::registerVehicle(int vid, uint64_t secret, double phase, int attack) {
    Enter_Method_Silent();
    members[vid] = Member{secret, phase, attack, simTime().dbl()};
}

// Handles of a revoked member valid in [from, to], each with the time after which an RSU may
// delete it (end of its epoch or pseudonym period).
std::vector<std::pair<uint64_t, double>> Authority::futureLinks(int vid, double from, double to) const {
    std::vector<std::pair<uint64_t, double>> out;
    const Member& m = members.at(vid);
    if (scheme == Scheme::ELGS) {
        for (int64_t e = (int64_t)std::floor(from / epochLen); e * epochLen <= to; ++e)
            out.push_back({epochTag(m.secret, e), (e + 1) * epochLen});
    } else if (scheme == Scheme::PKI) {
        // linkage-value style revocation of every pool slot
        for (int64_t k = (int64_t)std::floor((from + m.phase) / pseudoPeriod); k * pseudoPeriod - m.phase <= to; ++k)
            for (int s = 0; s <= ghosts; ++s) out.push_back({pseudonym(m.secret, k, s), (k + 1) * pseudoPeriod - m.phase});
    }
    return out;
}

void Authority::report(int rsu, int vid, uint64_t) {
    Enter_Method_Silent();
    // the report reaches the authority over the backhaul; opening happens on arrival
    auto* m = new cMessage("report");
    m->addPar("rsu") = rsu; m->addPar("vid") = vid;
    scheduleAt(simTime() + backhaul, m);
}

void Authority::handleMessage(cMessage* msg) {
    if (strcmp(msg->getName(), "report") == 0) {
        int vid = msg->par("vid").longValue(), rsu = msg->par("rsu").longValue();
        delete msg;
        if (revoked.count(vid)) return;
        int atk = members.count(vid) ? members[vid].attack : 0;
        // corroboration: the LTA opens only once enough different RSUs have reported the vehicle
        auto& from = reportRsus[vid]; from.insert(rsu);
        if ((int)from.size() < minReportRsus) {
            if (log) fprintf(log, "report,%.4f,%d,%d,%d\n", simTime().dbl(), vid, atk, rsu);
            return;
        }
        ++openings;
        if (atk == 0) { ++openingsBenign; openedBenign.insert(vid); } else openedAttacker.insert(vid);
        if (log) fprintf(log, "open,%.4f,%d,%d,%d\n", simTime().dbl(), vid, atk, rsu);
        if (members.count(vid) && members[vid].opened < 0) members[vid].opened = simTime().dbl();
        if (scheme == Scheme::GS) {
            // alarms are not linkable, so evidence is counted only after opening
            auto& v = openTimes[vid]; v.push_back(simTime().dbl());
            int recent = 0; for (double t : v) recent += (simTime().dbl() - t <= gsWindow);
            if (recent < gsOpenThreshold) return;
        }
        if (revokeEnabled) revoke(vid); else revoked.erase(vid);
        return;
    }
    if (msg == refresh) {
        // re-push the next window for every revoked member, so that RSU filters stay bounded
        double t = simTime().dbl();
        for (int vid : revoked) {
            auto* m = new cMessage("push");
            m->setContextPointer(new Push{futureLinks(vid, t, t + horizon), vid});
            scheduleAt(simTime() + pushDelay, m);
        }
        scheduleAt(simTime() + refreshPeriod, refresh);
        return;
    }
    if (strcmp(msg->getName(), "push") == 0) {
        auto* p = static_cast<Push*>(msg->getContextPointer());
        for (auto* r : rsus) r->addRevocation(p->links, p->vid);
        delete p; delete msg; return;
    }
    delete msg;
}

void Authority::revoke(int vid) {
    revoked.insert(vid);
    if (members.count(vid)) members[vid].revoked = simTime().dbl();
    int atk = members.count(vid) ? members[vid].attack : 0;
    if (log) fprintf(log, "revoke,%.4f,%d,%d,-1\n", simTime().dbl(), vid, atk);
    auto* m = new cMessage("push");
    m->setContextPointer(new Push{futureLinks(vid, simTime().dbl(), simTime().dbl() + horizon), vid});
    scheduleAt(simTime() + pushDelay, m);
}

void Authority::finish() {
    int nAtk = 0, revAtk = 0, revBen = 0;
    for (auto& [v, m] : members) { nAtk += m.attack != 0; if (revoked.count(v)) (m.attack ? revAtk : revBen)++; }
    recordScalar("members", members.size());
    recordScalar("attackers", nAtk);
    recordScalar("openings", openings);
    recordScalar("openingsBenign", openingsBenign);
    recordScalar("openedBenignVehicles", openedBenign.size());
    recordScalar("openedAttackers", openedAttacker.size());
    recordScalar("revokedAttackers", revAtk);
    recordScalar("revokedBenign", revBen);
    cancelAndDelete(refresh); refresh = nullptr;
    if (log) {
        // one row per member: registration (= entry into the network), first opening, revocation
        for (auto& [v, m] : members) fprintf(log, "member,%.4f,%d,%d,%.4f,%.4f\n", m.reg, v, m.attack, m.opened, m.revoked);
        fclose(log); log = nullptr;
    }
}

} // namespace ppmd
