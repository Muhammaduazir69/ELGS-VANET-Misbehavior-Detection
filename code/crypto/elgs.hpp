// Epoch-linkable short group signature on BLS12-381.
// BBS04 (Boneh, Boyen, Shacham, CRYPTO 2004) extended with a per-epoch linking
// tag T4 = B_e^x, B_e = H_G1("epoch" || e), proven with the same witness x.
#pragma once
#include <mcl/bls12_381.hpp>
#include <string>
#include <vector>
#include <cstdint>
#include <stdexcept>

namespace elgs {
using namespace mcl::bn;

struct GroupPublicKey { G1 g1, h, u, v; G2 g2, w; GT e_g1g2, e_hw, e_hg2; };
struct OpeningKey { Fr xi1, xi2; };
struct IssuerKey { Fr gamma; };
struct MemberKey { G1 A; Fr x; };
struct Signature {
    G1 T1, T2, T3, T4;          // T4 is the epoch linking tag
    Fr c, sa, sb, sx, sd1, sd2;
};

// Hash to G1 with the hash-to-curve method of RFC 9380 (simplified SWU, random-oracle
// suite) as implemented in mcl, with a protocol-specific domain-separation tag.
static const char DST_G1[] = "ELGS-V01-CS01-with-BLS12381G1_XMD:SHA-256_SSWU_RO_";

inline void init() {
    initPairing(mcl::BLS12_381);
    if (!setMapToMode(MCL_MAP_TO_MODE_HASH_TO_CURVE)) throw std::runtime_error("hash-to-curve mode unavailable");
}

inline G1 hashToG1(const std::string& m) {
    G1 P; hashAndMapToG1(P, m.data(), m.size(), DST_G1, sizeof(DST_G1) - 1); return P;
}

inline G1 epochBase(uint64_t epoch) { return hashToG1("ELGS-epoch-" + std::to_string(epoch)); }

inline void keygen(GroupPublicKey& gpk, OpeningKey& ok, IssuerKey& ik) {
    gpk.g1 = hashToG1("ELGS-g1"); hashAndMapToG2(gpk.g2, "ELGS-g2");
    Fr r; r.setByCSPRNG(); G1::mul(gpk.h, gpk.g1, r);
    ok.xi1.setByCSPRNG(); ok.xi2.setByCSPRNG();
    Fr i1, i2; Fr::inv(i1, ok.xi1); Fr::inv(i2, ok.xi2);
    G1::mul(gpk.u, gpk.h, i1); G1::mul(gpk.v, gpk.h, i2);   // u^xi1 = v^xi2 = h
    ik.gamma.setByCSPRNG(); G2::mul(gpk.w, gpk.g2, ik.gamma);
    pairing(gpk.e_g1g2, gpk.g1, gpk.g2);
    pairing(gpk.e_hw, gpk.h, gpk.w);
    pairing(gpk.e_hg2, gpk.h, gpk.g2);
}

inline MemberKey join(const GroupPublicKey& gpk, const IssuerKey& ik) {
    MemberKey mk; mk.x.setByCSPRNG(); Fr t; Fr::add(t, ik.gamma, mk.x); Fr::inv(t, t);
    G1::mul(mk.A, gpk.g1, t); return mk;                     // A = g1^{1/(gamma+x)}
}

// Fiat-Shamir challenge over a length-prefixed encoding of every input.
inline void putField(std::string& buf, const std::string& f) {
    uint32_t n = (uint32_t)f.size();
    buf.append(reinterpret_cast<const char*>(&n), 4); buf += f;
}

inline Fr challenge(const std::string& msg, uint64_t epoch, const Signature& s,
                    const G1& R1, const G1& R2, const GT& R3, const G1& R4,
                    const G1& R5, const G1& R6, bool linked = true) {
    std::string buf = "ELGS-FS";
    putField(buf, msg); putField(buf, std::to_string(epoch));
    putField(buf, s.T1.getStr(mcl::IoSerialize)); putField(buf, s.T2.getStr(mcl::IoSerialize));
    putField(buf, s.T3.getStr(mcl::IoSerialize)); if (linked) putField(buf, s.T4.getStr(mcl::IoSerialize));
    putField(buf, R1.getStr(mcl::IoSerialize)); putField(buf, R2.getStr(mcl::IoSerialize));
    putField(buf, R3.getStr(mcl::IoSerialize)); putField(buf, R4.getStr(mcl::IoSerialize));
    putField(buf, R5.getStr(mcl::IoSerialize)); if (linked) putField(buf, R6.getStr(mcl::IoSerialize));
    Fr c; c.setHashOf(buf); return c;
}

inline Signature sign(const GroupPublicKey& gpk, const MemberKey& mk,
                      const std::string& msg, uint64_t epoch, bool linked = true) {
    Signature s; Fr a, b, d1, d2, ra, rb, rx, rd1, rd2, t;
    a.setByCSPRNG(); b.setByCSPRNG();
    G1::mul(s.T1, gpk.u, a); G1::mul(s.T2, gpk.v, b);
    Fr::add(t, a, b); G1 ht; G1::mul(ht, gpk.h, t); G1::add(s.T3, mk.A, ht);
    G1 B; if (linked) { B = epochBase(epoch); G1::mul(s.T4, B, mk.x); } else { B.clear(); s.T4.clear(); }
    Fr::mul(d1, mk.x, a); Fr::mul(d2, mk.x, b);
    ra.setByCSPRNG(); rb.setByCSPRNG(); rx.setByCSPRNG(); rd1.setByCSPRNG(); rd2.setByCSPRNG();
    G1 R1, R2, R4, R5, R6, tmp; GT R3, e1, x1, x2, x3;
    G1::mul(R1, gpk.u, ra); G1::mul(R2, gpk.v, rb);
    pairing(e1, s.T3, gpk.g2);                                     // e(T3, g2)
    Fr nab, nd; Fr::add(nab, ra, rb); Fr::neg(nab, nab); Fr::add(nd, rd1, rd2); Fr::neg(nd, nd);
    GT::pow(x1, e1, rx); GT::pow(x2, gpk.e_hw, nab); GT::pow(x3, gpk.e_hg2, nd);
    GT::mul(R3, x1, x2); GT::mul(R3, R3, x3);
    Fr n1; Fr::neg(n1, rd1); G1::mul(R4, s.T1, rx); G1::mul(tmp, gpk.u, n1); G1::add(R4, R4, tmp);
    Fr n2; Fr::neg(n2, rd2); G1::mul(R5, s.T2, rx); G1::mul(tmp, gpk.v, n2); G1::add(R5, R5, tmp);
    if (linked) G1::mul(R6, B, rx); else R6.clear();
    s.c = challenge(msg, epoch, s, R1, R2, R3, R4, R5, R6, linked);
    auto resp = [&](Fr& out, const Fr& r, const Fr& w) { Fr cw; Fr::mul(cw, s.c, w); Fr::add(out, r, cw); };
    resp(s.sa, ra, a); resp(s.sb, rb, b); resp(s.sx, rx, mk.x); resp(s.sd1, rd1, d1); resp(s.sd2, rd2, d2);
    return s;
}

inline bool verify(const GroupPublicKey& gpk, const std::string& msg, uint64_t epoch,
                   const Signature& s, bool linked = true) {
    Fr nc; Fr::neg(nc, s.c); G1 R1, R2, R4, R5, R6, tmp;
    G1::mul(R1, gpk.u, s.sa); G1::mul(tmp, s.T1, nc); G1::add(R1, R1, tmp);
    G1::mul(R2, gpk.v, s.sb); G1::mul(tmp, s.T2, nc); G1::add(R2, R2, tmp);
    // R3 = e(T3,g2)^sx e(h,w)^{-sa-sb} e(h,g2)^{-sd1-sd2} (e(T3,w)/e(g1,g2))^c
    // computed as one multi-pairing: e(T3, g2^sx w^c) * e(h,w)^.. * e(h,g2)^.. / e(g1,g2)^c
    G2 q, qw; G2::mul(q, gpk.g2, s.sx); G2::mul(qw, gpk.w, s.c); G2::add(q, q, qw);
    GT R3, x2, x3, x4; pairing(R3, s.T3, q);
    Fr nab, nd; Fr::add(nab, s.sa, s.sb); Fr::neg(nab, nab); Fr::add(nd, s.sd1, s.sd2); Fr::neg(nd, nd);
    GT::pow(x2, gpk.e_hw, nab); GT::pow(x3, gpk.e_hg2, nd); GT::pow(x4, gpk.e_g1g2, nc);
    GT::mul(R3, R3, x2); GT::mul(R3, R3, x3); GT::mul(R3, R3, x4);
    Fr nd1, nd2; Fr::neg(nd1, s.sd1); Fr::neg(nd2, s.sd2);
    G1::mul(R4, s.T1, s.sx); G1::mul(tmp, gpk.u, nd1); G1::add(R4, R4, tmp);
    G1::mul(R5, s.T2, s.sx); G1::mul(tmp, gpk.v, nd2); G1::add(R5, R5, tmp);
    if (linked) { G1 B = epochBase(epoch); G1::mul(R6, B, s.sx); G1::mul(tmp, s.T4, nc); G1::add(R6, R6, tmp); }
    else R6.clear();
    Fr c2 = challenge(msg, epoch, s, R1, R2, R3, R4, R5, R6, linked);
    return c2 == s.c;
}

// Opening: A = T3 - xi1*T1 - xi2*T2 (additive notation).
inline G1 open(const OpeningKey& ok, const Signature& s) {
    G1 a, b, A; G1::mul(a, s.T1, ok.xi1); G1::mul(b, s.T2, ok.xi2);
    G1::sub(A, s.T3, a); G1::sub(A, A, b); return A;
}

// Tag the LTA precomputes for a revoked member and future epoch e.
inline G1 futureTag(const MemberKey& mk, uint64_t epoch) {
    G1 T; G1::mul(T, epochBase(epoch), mk.x); return T;
}

inline size_t sigBytes() { return 4 * 48 + 6 * 32; }    // 4 compressed G1 + 6 Fr
} // namespace elgs
