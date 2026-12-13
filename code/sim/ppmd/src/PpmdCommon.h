// Shared definitions: schemes, link identifiers, identity-free features, and a
// random-forest evaluator loaded from a text export of a scikit-learn model.
#pragma once
#include <cmath>
#include <cstdint>
#include <fstream>
#include <string>
#include <vector>
#include <stdexcept>
#include "veins/base/utils/Coord.h"

namespace ppmd {

enum class Scheme { PKI = 0, GS = 1, ELGS = 2 };

inline Scheme parseScheme(const std::string& s) {
    if (s == "PKI") return Scheme::PKI;
    if (s == "GS") return Scheme::GS;
    if (s == "ELGS") return Scheme::ELGS;
    throw std::runtime_error("unknown scheme " + s);
}

inline uint64_t mix64(uint64_t x) {
    x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL; x ^= x >> 27; x *= 0x94d049bb133111ebULL; x ^= x >> 31;
    return x;
}
// Stand-in for T4 = H(e)^x: deterministic in (member secret, epoch), unlinkable otherwise.
inline uint64_t epochTag(uint64_t secret, int64_t epoch) { return mix64(secret ^ mix64(0xE0C4ULL + (uint64_t)epoch)); }
// Pseudonym certificate handle for pseudonym-period index k and pool slot s.
inline uint64_t pseudonym(uint64_t secret, int64_t k, int slot) {
    return mix64(secret ^ mix64(0x9C1ULL + (uint64_t)k * 64 + (uint64_t)slot) ^ 0x5555);
}

constexpr int NFEAT = 15;
constexpr double EMA_W = 0.1;      // smoothing of the RSSI residual during a stationary claim
constexpr int ANCHOR_N = 5;        // residuals averaged to anchor a stationary claim
constexpr double HIST_MAX = 5.0;     // seconds; previous-beacon features need a beacon this recent
constexpr double STATE_MAX = 60.0;   // seconds; tag state kept for the long-memory features

struct LinkState { veins::Coord pos, spd; double t = -1, ema = 0, anchorSum = 0, kinSum = 0, qSum = 0; int n = 0, anchorN = 0, kinN = 0; };

// A beacon continues a stationary claim when it is linked to its predecessor and
// reports (almost) the same position.
inline bool stationary(const double x[]) { return x[3] > 0 && x[5] < 0.5; }

// Stationary-claim state after residual r: anchor = mean of the first ANCHOR_N
// residuals of the claim, ema = smoothed residual. Returns the drift ema - anchor.
inline double stepAnchor(LinkState& s, bool stat, double r) {
    if (!stat) { s.anchorN = 0; return -999.0; }
    if (s.anchorN == 0) { s.anchorSum = r; s.anchorN = 1; s.ema = r; }
    else { if (s.anchorN < ANCHOR_N) { s.anchorSum += r; ++s.anchorN; } s.ema = (1 - EMA_W) * s.ema + EMA_W * r; }
    return s.ema - s.anchorSum / s.anchorN;
}

// Identity-free features of one received beacon. 'prev' is the last beacon with
// the same link identifier seen by this observer (n == 0 when none).
inline void features(const veins::Coord& obs, const veins::Coord& p, const veins::Coord& v,
                     double t, double rssi_dBm, const LinkState& prev, double out[NFEAT]) {
    double sp = v.length();
    out[0] = (p - obs).length();
    out[1] = rssi_dBm;
    out[2] = sp;
    bool has = prev.n > 0 && t - prev.t <= HIST_MAX && t > prev.t;
    out[3] = has ? 1.0 : 0.0;
    for (int k = 4; k < NFEAT; ++k) out[k] = -1.0;
    out[10] = std::min(prev.n, 1000);
    // path-loss-compensated RSSI: roughly constant for an honest sender whose
    // claimed position moves with its true one
    out[11] = rssi_dBm + 20.0 * std::log10(std::max(out[0], 1.0));
    out[12] = -999.0;
    // long memory over the whole tag history (not limited to HIST_MAX)
    out[13] = prev.kinN > 0 ? prev.kinSum / prev.kinN : -1.0;
    out[14] = (prev.qSum + out[11]) / (prev.n + 1);
    if (!has) return;
    double dt = t - prev.t, sp0 = prev.spd.length();
    veins::Coord d = p - prev.pos; double disp = d.length();
    out[4] = dt;
    out[5] = disp;
    out[6] = std::fabs(disp - 0.5 * (sp + sp0) * dt);
    out[7] = std::fabs(sp - sp0) / dt;
    if (disp > 0.5 && sp > 0.5) {
        double c = (d.x * v.x + d.y * v.y) / (disp * sp);
        out[8] = std::acos(std::max(-1.0, std::min(1.0, c)));
    }
    out[9] = disp / dt;
    // drift of the residual since a stationary claim began: near zero for a car
    // that has really stopped, growing for a sender that keeps moving
    LinkState tmp = prev;
    out[12] = stepAnchor(tmp, stationary(out), out[11]);
    out[13] = (prev.kinSum + out[6]) / (prev.kinN + 1);
}

// Update of the link state after a beacon with feature vector x has been seen.
inline void advance(LinkState& s, const veins::Coord& p, const veins::Coord& v, double t, const double x[NFEAT]) {
    stepAnchor(s, stationary(x), x[11]);
    if (x[3] > 0) { s.kinSum += x[6]; ++s.kinN; }
    s.qSum += x[11];
    s.pos = p; s.spd = v; s.t = t; ++s.n;
}

class RandomForest {
public:
    struct Node { int f; double thr; int l, r; double p; };
    void load(const std::string& path) {
        std::ifstream in(path); if (!in) throw std::runtime_error("cannot open model " + path);
        int nt; in >> nt; trees_.resize(nt);
        for (auto& tr : trees_) { int nn; in >> nn; tr.resize(nn);
            for (auto& n : tr) in >> n.f >> n.thr >> n.l >> n.r >> n.p; }
        if (!in) throw std::runtime_error("malformed model " + path);
    }
    bool loaded() const { return !trees_.empty(); }
    double predict(const double* x) const {
        double s = 0;
        for (auto& tr : trees_) { int i = 0;
            while (tr[i].l >= 0) i = (x[tr[i].f] <= tr[i].thr) ? tr[i].l : tr[i].r;
            s += tr[i].p; }
        return s / trees_.size();
    }
private:
    std::vector<std::vector<Node>> trees_;
};

} // namespace ppmd
