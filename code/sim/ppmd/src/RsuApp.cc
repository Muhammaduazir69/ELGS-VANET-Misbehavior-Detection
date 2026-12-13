#include "RsuApp.h"
#include "Authority.h"
#include "veins/base/phyLayer/PhyToMacControlInfo.h"
#include "veins/modules/phy/DeciderResult80211.h"

using namespace veins;
namespace ppmd {

Define_Module(RsuApp);

namespace {
struct Job { Beacon* b; double rssi; double arrival; };
}

void RsuApp::initialize(int stage) {
    DemoBaseApplLayer::initialize(stage);
    if (stage != 0) return;
    scheme = parseScheme(par("scheme").stdstringValue());
    cores = par("cores"); chunkMax = par("chunkMax"); sigBytes = par("rootSigBytes");
    verifyCost = par("verifyCost"); certVerifyCost = par("certVerifyCost"); certCacheTime = par("certCacheTime"); detectCost = par("detectCost"); pairingCost = par("pairingCost");
    cfLookupCost = par("cfLookupCost"); signCost = par("signCost"); cfFpr = par("cfFpr");
    freshness = par("freshness"); maxQueue = par("maxQueueDelay"); tau = par("tau");
    tauEvid[0] = par("tauEvid"); tauEvid[1] = par("tauEvidStat");
    batchInterval = par("batchInterval"); attackStart = par("attackStart"); epochLen = par("epochLength");
    // per-context alarm rates: context 0 = moving claim, 1 = stationary claim
    double alpha = par("sprtAlpha"), beta = par("sprtBeta");
    for (int k = 0; k < 2; ++k) {
        double pa = par(k ? "sprtTprStat" : "sprtTpr"), pb = par(k ? "sprtFprStat" : "sprtFpr");
        llrAlarm[k] = std::log(pa / pb); llrQuiet[k] = std::log((1 - pa) / (1 - pb));
    }
    llrUpper = std::log((1 - beta) / alpha); llrLower = std::log(beta / (1 - alpha));
    ctxStrat = par("contextStratified"); useHistory = par("useHistory");
    reportFirst = par("reportRule").stdstringValue() == "first"; signPerChunk = par("signPerChunk");
    std::string model = par("modelFile").stdstringValue();
    if (!model.empty()) rf.load(model);
    coreFree.assign(cores, 0.0);
    queueDelay.setName("queueDelay"); serviceTime.setName("serviceTime");
    logFeatures = par("logFeatures");
    if (logFeatures) {
        std::string fn = par("featureFile").stdstringValue();
        featLog = fopen(fn.c_str(), "w");
        if (!featLog) throw cRuntimeError("cannot open %s", fn.c_str());
        rxLog = fopen((fn.substr(0, fn.size() - 13) + ".rx.csv").c_str(), "w");
        if (rxLog) fprintf(rxLog, "rsu,t,vehicle,attack\n");
        fprintf(featLog, "rsu,t,d_obs,rssi,speed,has_prev,dt,disp,kin_resid,accel,head_dev,impl_speed,n_linked,rssi_res,rssi_drift,kin_mean,res_mean,label,attack,vehicle,ghost,epoch,px,py,vx,vy,link\n");
    }
    auth = check_and_cast<Authority*>(getModuleByPath("<root>.authority"));
    auth->registerRsu(this);
    batchTimer = new cMessage("batch");
    scheduleAt(simTime() + batchInterval + uniform(0, batchInterval), batchTimer);
}

double RsuApp::revocationCost() const {
    // GS (verifier-local revocation): one pairing per revoked member; otherwise one filter lookup
    return scheme == Scheme::GS ? 0.0 : cfLookupCost;
}

void RsuApp::onWSM(BaseFrame1609_4* wsm) {
    auto* b = dynamic_cast<Beacon*>(wsm);
    if (!b) return;
    // 0: beacon of an honest vehicle, 1: falsified beacon, 2: truthful beacon of an attacker
    int g = b->getGtFalse() ? 1 : (b->getGtAttack() != 0 ? 2 : 0);
    double now = simTime().dbl();
    if (b->getGenTime().dbl() >= attackStart) ++rx[g];
    if (rxLog) fprintf(rxLog, "%d,%.4f,%d,%d\n", getParentModule()->getIndex(), b->getGenTime().dbl(), b->getGtVehicle(), b->getGtAttack());
    if (now - b->getGenTime().dbl() > freshness) { ++dropStale[g]; return; }
    // epoch must match the timestamp (Algorithm 1, line 1)
    if (scheme == Scheme::ELGS && b->getEpoch() != (int)std::floor(b->getGenTime().dbl() / epochLen)) { ++dropStale[g]; return; }
    // ELGS/PKI: tag (or pseudonym) lookup before any signature work (Algorithm 1, line 3).
    // A cuckoo false positive is a property of the tag's fingerprint: the same tag collides
    // in every RSU filter for its whole epoch.
    if (scheme != Scheme::GS) {
        bool hit = revokedLinks.count(b->getLinkId()) > 0;
        if (!hit && scheme == Scheme::ELGS && !revokedLinks.empty()
            && (double)(mix64(b->getLinkId() ^ 0xCF0CF0ULL) >> 11) * 0x1.0p-53 < cfFpr) { hit = true; ++falseRevocationHits; }
        if (hit) { if (b->getGenTime().dbl() >= attackStart) ++dropRevoked[g]; return; }
    }
    // PKI and ELGS: a digest-mode beacon can be verified only if the RSU already holds the
    // sender's certificate; a certificate seen for the first time costs one extra verification
    double extra = 0;
    if (scheme != Scheme::GS) {
        auto c = certCache.find(b->getLinkId());
        if (b->getCertAttached()) {
            if (c == certCache.end()) { extra = certVerifyCost; ++certVerifies; }
            certCache[b->getLinkId()] = now;
        } else if (c == certCache.end()) {
            if (b->getGenTime().dbl() >= attackStart) ++dropNoCert[g];
            return;
        } else c->second = now;
    }
    auto* res = check_and_cast<DeciderResult80211*>(check_and_cast<PhyToMacControlInfo*>(wsm->getControlInfo())->getDeciderResult());
    double svc = verifyCost + extra + detectCost;
    auto it = std::min_element(coreFree.begin(), coreFree.end());
    double start = std::max(now, *it);
    if (start - now > maxQueue) { ++dropStale[g]; return; }
    *it = start + svc; busy += svc;
    if (b->getGenTime().dbl() >= attackStart) { queueDelay.collect(start - now); serviceTime.collect(svc); }
    auto* done = new cMessage("verified");
    done->setContextPointer(new Job{b->dup(), res->getRecvPower_dBm(), now});
    scheduleAt(start + svc, done);
}

void RsuApp::handleSelfMsg(cMessage* msg) {
    if (msg == batchTimer) { flushBatch(); scheduleAt(simTime() + batchInterval, batchTimer); return; }
    if (strcmp(msg->getName(), "verified") == 0) {
        auto* j = static_cast<Job*>(msg->getContextPointer());
        process(j->b, j->rssi);
        delete j->b; delete j; delete msg; return;
    }
    DemoBaseApplLayer::handleSelfMsg(msg);
}

void RsuApp::process(Beacon* b, double rssi) {
    // 0: beacon of an honest vehicle, 1: falsified beacon, 2: truthful beacon of an attacker
    int g = b->getGtFalse() ? 1 : (b->getGtAttack() != 0 ? 2 : 0);
    bool measured = b->getGenTime().dbl() >= attackStart;
    uint64_t link = b->getLinkId();
    // GS: native BBS04 revocation (group-key update): a revoked member's signatures no longer
    // verify; the verification cost is the same as for any other beacon
    if (scheme == Scheme::GS && revokedVehicles.count(b->getGtVehicle()) > 0) { if (measured) ++dropRevoked[g]; return; }

    double t = simTime().dbl(), x[NFEAT];
    LinkState none; LinkState& prev = (scheme == Scheme::GS || !useHistory) ? none : hist[link];
    features(curPosition, b->getClaimedPos(), b->getClaimedSpeed(), b->getGenTime().dbl(), rssi, prev, x);
    if (featLog) {
        fprintf(featLog, "%d,%.4f", getParentModule()->getIndex(), b->getGenTime().dbl());
        for (int k = 0; k < NFEAT; ++k) fprintf(featLog, ",%.5g", x[k]);
        fprintf(featLog, ",%d,%d,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%llu\n", g, b->getGtAttack(), b->getGtVehicle(), b->getGtGhost() ? 1 : 0,
                b->getEpoch(), b->getClaimedPos().x, b->getClaimedPos().y, b->getClaimedSpeed().x, b->getClaimedSpeed().y,
                (unsigned long long)link);
    }
    if (scheme != Scheme::GS && useHistory) advance(prev, b->getClaimedPos(), b->getClaimedSpeed(), b->getGenTime().dbl(), x);

    // two tiers: a beacon is withheld from endorsement when p > tau (protects
    // receivers); it counts as evidence against its tag only when p > tauEvid[ctx]
    double p = rf.loaded() ? rf.predict(x) : 0.0;
    bool alarm = rf.loaded() && p > tau;
    int ctx = (ctxStrat && x[2] < 0.5) ? 1 : 0;
    bool evid = rf.loaded() && p > tauEvid[ctx];
    if (!alarm) { if (measured) ++accepted[g]; batch.push_back(b->getDigest()); }
    else if (measured) ++alarms[g];
    if (evid && measured) ++evidence[g];

    if (!rf.loaded()) return;
    if (scheme == Scheme::GS) {
        if (evid) { ++reports; auth->report(getParentModule()->getIndex(), b->getGtVehicle(), link); }
        return;
    }
    if (reported.count(link)) return;
    if (reportFirst) {                             // ablation: no sequential test
        if (evid) { reported.insert(link); ++reports; auth->report(getParentModule()->getIndex(), b->getGtVehicle(), link); }
        return;
    }
    double& L = llr[link];
    L += evid ? llrAlarm[ctx] : llrQuiet[ctx];
    if (L <= llrLower) L = 0;                      // evidence favors benign: restart the test
    if (L >= llrUpper) { reported.insert(link); ++reports; auth->report(getParentModule()->getIndex(), b->getGtVehicle(), link); }
}

void RsuApp::flushBatch() {
    // forget link history older than the feature horizon
    double t = simTime().dbl();
    for (auto it = hist.begin(); it != hist.end();) it = (t - it->second.t > STATE_MAX) ? hist.erase(it) : std::next(it);
    for (auto it = certCache.begin(); it != certCache.end();) it = (t - it->second > certCacheTime) ? certCache.erase(it) : std::next(it);
    for (auto it = revokedExpiry.begin(); it != revokedExpiry.end();) {
        if (it->second < t) { revokedLinks.erase(it->first); it = revokedExpiry.erase(it); } else ++it;
    }
    maxFilter = std::max(maxFilter, (long)revokedLinks.size());
    if (batch.empty()) return;
    int n = batch.size(), nChunks = (n + chunkMax - 1) / chunkMax;
    int depth = nChunks > 1 ? (int)std::ceil(std::log2((double)nChunks)) : 0;
    auto it = std::min_element(coreFree.begin(), coreFree.end());
    *it = std::max(*it, t) + signCost; busy += signCost;      // one root signature per batch
    if (signPerChunk) depth = 0;                                // ablation: chunks signed one by one, no tree
    for (int c = 0; c < nChunks; ++c) {
        if (signPerChunk && c > 0) { *it += signCost; busy += signCost; }
        auto* e = new Endorsement("endorse");
        populateWSM(e);
        int k0 = c * chunkMax, k1 = std::min(n, k0 + chunkMax);
        e->setRsuId(getParentModule()->getIndex()); e->setBatchId(batchId);
        e->setChunkIdx(c); e->setNChunks(nChunks);
        e->setDigestsArraySize(k1 - k0);
        for (int k = k0; k < k1; ++k) e->setDigests(k - k0, batch[k]);
        int bytes = signPerChunk ? 16 + 16 * (k1 - k0) + sigBytes : 16 + 16 * (k1 - k0) + 32 + sigBytes + 32 * depth;   // 16-byte identifiers
        e->setByteLength(bytes);
        e->setUserPriority(beaconUserPriority);
        ++endorseFrames; endorseBytes += bytes;
        sendDelayedDown(e, std::max(0.0, *it - t) + (signPerChunk ? 0.0 : c * 1e-4));
    }
    maxChunks = std::max(maxChunks, (long)nChunks);
    batch.clear(); ++batchId;
}

void RsuApp::addRevocation(const std::vector<std::pair<uint64_t, double>>& links, int vid) {
    Enter_Method_Silent();
    if (scheme == Scheme::GS) { revokedVehicles.insert(vid); return; }
    for (auto& [l, exp] : links) { revokedLinks.insert(l); revokedExpiry[l] = std::max(revokedExpiry[l], exp); }
    maxFilter = std::max(maxFilter, (long)revokedLinks.size());
}

void RsuApp::finish() {
    DemoBaseApplLayer::finish();
    const char* nm[3] = {"Benign", "False", "Truthful"};
    for (int g = 0; g < 3; ++g) {
        recordScalar((std::string("rx") + nm[g]).c_str(), rx[g]);
        recordScalar((std::string("alarm") + nm[g]).c_str(), alarms[g]);
        recordScalar((std::string("accepted") + nm[g]).c_str(), accepted[g]);
        recordScalar((std::string("evidence") + nm[g]).c_str(), evidence[g]);
        recordScalar((std::string("dropRevoked") + nm[g]).c_str(), dropRevoked[g]);
        recordScalar((std::string("dropStale") + nm[g]).c_str(), dropStale[g]);
        recordScalar((std::string("dropNoCert") + nm[g]).c_str(), dropNoCert[g]);
    }
    recordScalar("falseRevocationHits", falseRevocationHits);
    recordScalar("reports", reports);
    recordScalar("certVerifies", certVerifies);
    recordScalar("endorseFrames", endorseFrames);
    recordScalar("endorseBytes", endorseBytes);
    recordScalar("utilization", busy / (cores * simTime().dbl()));
    recordScalar("revokedEntries", scheme == Scheme::GS ? revokedVehicles.size() : revokedLinks.size());
    recordScalar("maxFilterEntries", maxFilter);
    recordScalar("maxChunks", maxChunks);
    queueDelay.recordAs("queueDelay"); serviceTime.recordAs("serviceTime");
    if (featLog) { fclose(featLog); featLog = nullptr; }
    if (rxLog) { fclose(rxLog); rxLog = nullptr; }
    cancelAndDelete(batchTimer); batchTimer = nullptr;
}

} // namespace ppmd
