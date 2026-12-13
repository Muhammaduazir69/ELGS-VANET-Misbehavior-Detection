// Correctness tests and microbenchmarks for the RSU and OBU security pipeline.
// Output: JSON on stdout (median and IQR of per-operation time in microseconds).
#include "elgs.hpp"
#include "cuckoo.hpp"
#include <openssl/evp.h>
#include <openssl/ec.h>
#include <openssl/sha.h>
#include <chrono>
#include <cstdio>
#include <algorithm>
#include <functional>
#include <map>
#include <cassert>

using namespace mcl::bn;
using clk = std::chrono::steady_clock;
static std::map<std::string, std::vector<double>> R;

static void timeit(const std::string& name, int reps, const std::function<void()>& f) {
    for (int i = 0; i < std::max(3, reps / 10); ++i) f();      // warm-up
    auto& v = R[name];
    for (int i = 0; i < reps; ++i) {
        auto t0 = clk::now(); f(); auto t1 = clk::now();
        v.push_back(std::chrono::duration<double, std::micro>(t1 - t0).count());
    }
}
static double q(std::vector<double> v, double p) {
    std::sort(v.begin(), v.end()); return v[size_t(p * (v.size() - 1))];
}

struct Ecdsa {
    EVP_PKEY* key = nullptr;
    Ecdsa() { key = EVP_EC_gen("P-256"); }
    ~Ecdsa() { EVP_PKEY_free(key); }
    std::vector<uint8_t> sign(const uint8_t* m, size_t n) {
        EVP_MD_CTX* c = EVP_MD_CTX_new(); size_t sl = 0;
        EVP_DigestSignInit(c, nullptr, EVP_sha256(), nullptr, key);
        EVP_DigestSign(c, nullptr, &sl, m, n); std::vector<uint8_t> s(sl);
        EVP_DigestSign(c, s.data(), &sl, m, n); s.resize(sl); EVP_MD_CTX_free(c); return s;
    }
    std::vector<uint8_t> pub() const {          // uncompressed SEC1 point, 65 bytes
        std::vector<uint8_t> b(65); size_t l = 0;
        EVP_PKEY_get_octet_string_param(key, "pub", b.data(), b.size(), &l); b.resize(l); return b;
    }
    bool verify(const uint8_t* m, size_t n, const std::vector<uint8_t>& s) {
        EVP_MD_CTX* c = EVP_MD_CTX_new();
        EVP_DigestVerifyInit(c, nullptr, EVP_sha256(), nullptr, key);
        int ok = EVP_DigestVerify(c, s.data(), s.size(), m, n); EVP_MD_CTX_free(c); return ok == 1;
    }
};

using Digest = std::array<uint8_t, 32>;
static Digest sha(const void* p, size_t n) { Digest d; SHA256((const uint8_t*)p, n, d.data()); return d; }
static Digest hpair(const Digest& a, const Digest& b) {
    uint8_t buf[65]; buf[0] = 0x01; memcpy(buf + 1, a.data(), 32); memcpy(buf + 33, b.data(), 32);
    return sha(buf, 65);                                           // 0x01 domain-separates inner nodes
}
// Builds the Merkle tree; returns root and fills proof for leaf idx.
static Digest merkle(std::vector<Digest> lv, size_t idx, std::vector<Digest>* proof) {
    while (lv.size() > 1) {
        if (lv.size() & 1) lv.push_back(lv.back());
        if (proof) proof->push_back(lv[idx ^ 1]);
        std::vector<Digest> up;
        for (size_t i = 0; i < lv.size(); i += 2) up.push_back(hpair(lv[i], lv[i + 1]));
        lv.swap(up); idx >>= 1;
    }
    return lv[0];
}
static bool merkleCheck(Digest leaf, size_t idx, const std::vector<Digest>& proof, const Digest& root) {
    for (auto& s : proof) { leaf = (idx & 1) ? hpair(s, leaf) : hpair(leaf, s); idx >>= 1; }
    return leaf == root;
}

int main(int argc, char** argv) {
    int reps = argc > 1 ? atoi(argv[1]) : 1000;
    elgs::init();
    elgs::GroupPublicKey gpk; elgs::OpeningKey ok; elgs::IssuerKey ik;
    elgs::keygen(gpk, ok, ik);
    elgs::MemberKey mk = elgs::join(gpk, ik), mk2 = elgs::join(gpk, ik);
    std::string msg(64, 'b');   // 64-byte beacon body (position, speed, heading, time)

    // ---- correctness tests ----
    auto s1 = elgs::sign(gpk, mk, msg, 7), s2 = elgs::sign(gpk, mk, msg, 7),
         s3 = elgs::sign(gpk, mk, msg, 8), s4 = elgs::sign(gpk, mk2, msg, 7);
    int fails = 0, ntests = 0;
    auto check = [&](bool bad) { ++ntests; fails += bad ? 1 : 0; };
    check(!elgs::verify(gpk, msg, 7, s1));
    check(elgs::verify(gpk, msg + "x", 7, s1));                  // modified body rejected
    check(elgs::verify(gpk, msg, 8, s1));                        // wrong epoch rejected
    check(!(s1.T4 == s2.T4));                                    // linkable within epoch
    check((s1.T4 == s3.T4));                                     // fresh tag next epoch
    check((s1.T4 == s4.T4));                                     // members differ
    check(!(elgs::open(ok, s1) == mk.A));                        // opening recovers A_i
    check(!(elgs::futureTag(mk, 8) == s3.T4));                   // LTA-precomputed tag matches
    auto bad = s1; bad.T4 = s4.T4; check(elgs::verify(gpk, msg, 7, bad));  // tag swap rejected
    auto bad2 = s1; Fr one; one = 1; Fr::add(bad2.sx, bad2.sx, one); check(elgs::verify(gpk, msg, 7, bad2));

    // ---- group-signature timings ----
    timeit("elgs_sign", reps, [&] { auto s = elgs::sign(gpk, mk, msg, 7); });
    timeit("elgs_verify", reps, [&] { volatile bool b = elgs::verify(gpk, msg, 7, s1); (void)b; });
    auto sp = elgs::sign(gpk, mk, msg, 7, false);
    check(!elgs::verify(gpk, msg, 7, sp, false));
    check(elgs::verify(gpk, msg + "x", 7, sp, false));
    timeit("bbs_sign", reps, [&] { auto s = elgs::sign(gpk, mk, msg, 7, false); });
    timeit("bbs_verify", reps, [&] { volatile bool b = elgs::verify(gpk, msg, 7, sp, false); (void)b; });
    timeit("elgs_open", reps, [&] { auto A = elgs::open(ok, s1); });
    timeit("pairing", reps, [&] { GT e; pairing(e, s1.T3, gpk.g2); });
    timeit("lta_future_tag", reps, [&] { auto T = elgs::futureTag(mk, 9); });

    // ---- ECDSA P-256 (IEEE 1609.2 pseudonym baseline and RSU batch endorsement) ----
    Ecdsa ec; auto es = ec.sign((const uint8_t*)msg.data(), msg.size());
    check(!ec.verify((const uint8_t*)msg.data(), msg.size(), es));
    timeit("ecdsa_sign", reps, [&] { auto s = ec.sign((const uint8_t*)msg.data(), msg.size()); });
    timeit("ecdsa_verify", reps, [&] { volatile bool b = ec.verify((const uint8_t*)msg.data(), msg.size(), es); (void)b; });

    // ---- epoch certificate: one ELGS signature binds a fresh ECDSA key to (tag, epoch) ----
    // cert = "CERT" || e || pk_{i,e}; beacons of epoch e are then signed with ECDSA under pk_{i,e}
    auto certMsg = [](int e, const std::vector<uint8_t>& pk) {
        std::string c = "CERT"; c.append((const char*)&e, 4); c.append((const char*)pk.data(), pk.size()); return c; };
    Ecdsa eph; auto pk = eph.pub();
    std::string cm = certMsg(7, pk);
    auto cs = elgs::sign(gpk, mk, cm, 7);
    check(!elgs::verify(gpk, cm, 7, cs));                        // epoch certificate verifies
    check(elgs::verify(gpk, certMsg(8, pk), 8, cs));             // replayed into another epoch: rejected
    { Ecdsa other; check(elgs::verify(gpk, certMsg(7, other.pub()), 7, cs)); }  // key substitution: rejected
    { auto eb = eph.sign((const uint8_t*)msg.data(), msg.size());
      check(!eph.verify((const uint8_t*)msg.data(), msg.size(), eb));         // beacon under the certified key
      check(eph.verify((const uint8_t*)msg.data(), msg.size(), es)); }        // beacon under an uncertified key: rejected
    { Ecdsa ghost; auto cs2 = elgs::sign(gpk, mk, certMsg(7, ghost.pub()), 7);
      check(!(cs2.T4 == cs.T4)); }                               // second key, same epoch: same tag (Sybil linkable)
    timeit("epoch_cert_sign", reps, [&] { auto s_ = elgs::sign(gpk, mk, cm, 7); });
    timeit("epoch_cert_verify", reps, [&] { volatile bool b = elgs::verify(gpk, cm, 7, cs); (void)b; });
    timeit("ecdsa_keygen", reps, [&] { Ecdsa k_; });
    R["epoch_cert_bytes"] = {double(4 + pk.size() + elgs::sigBytes())};
    R["ecdsa_pub_bytes"] = {double(pk.size())};

    // ---- Merkle batch endorsement ----
    std::map<int, std::vector<double>> mbuild, mcheck;
    for (int n : {8, 16, 32, 64, 128, 256}) {
        std::vector<Digest> leaves(n);
        // leaf = SHA-256(0x00 || id), id = first 16 bytes of SHA-256(beacon || signature)
        for (int i = 0; i < n; ++i) { std::string m = msg + std::to_string(i); Digest full = sha(m.data(), m.size());
            uint8_t lb[17]; lb[0] = 0x00; memcpy(lb + 1, full.data(), 16); leaves[i] = sha(lb, 17); }
        std::vector<Digest> proof; Digest root = merkle(leaves, 3, &proof);
        check(!merkleCheck(leaves[3], 3, proof, root));
        auto badleaf = leaves[3]; badleaf[0] ^= 1; check(merkleCheck(badleaf, 3, proof, root));
        timeit("merkle_build_" + std::to_string(n), std::max(50, reps / 4), [&] { auto r = merkle(leaves, 0, nullptr); });
        timeit("merkle_verify_" + std::to_string(n), reps, [&] { volatile bool b = merkleCheck(leaves[3], 3, proof, root); (void)b; });
    }
    timeit("sha256_64B", reps, [&] { auto d = sha(msg.data(), msg.size()); });

    // ---- cuckoo filter revocation check vs linear (VLR-style) check ----
    std::string tagBytes = s1.T4.getStr(mcl::IoSerialize);
    for (size_t N : {1000, 10000, 100000, 1000000}) {
        CuckooFilter cf(N); std::mt19937_64 g(1); size_t ins = 0;
        for (size_t i = 0; i < N; ++i) { uint64_t k[6] = {g(), g(), g(), g(), g(), g()}; ins += cf.insert((uint8_t*)k, 48); }
        check((ins != N));
        // empirical false-positive rate on 2e6 random non-members
        size_t fp = 0, trials = 2000000; std::mt19937_64 g2(99);
        for (size_t i = 0; i < trials; ++i) { uint64_t k[6] = {g2(), g2(), g2(), g2(), g2(), g2()}; fp += cf.contains((uint8_t*)k, 48); }
        R["cf_fpr_" + std::to_string(N)] = {double(fp) / trials};
        R["cf_bytes_" + std::to_string(N)] = {double(cf.bytes())};
        R["cf_load_" + std::to_string(N)] = {cf.load()};
        timeit("cf_lookup_" + std::to_string(N), reps * 10, [&] { volatile bool b = cf.contains((const uint8_t*)tagBytes.data(), tagBytes.size()); (void)b; });
        CuckooFilter cf2(N); std::mt19937_64 g3(5);
        timeit("cf_insert_" + std::to_string(N), std::min<size_t>(N * 9 / 10, 50000), [&] { uint64_t k[6] = {g3(), g3(), g3(), g3(), g3(), g3()}; cf2.insert((uint8_t*)k, 48); });
    }
    // verifier-local revocation (Boneh-Shacham CCS'04 style): one pairing per revocation token,
    // compared against a per-signature value; measured end to end for list sizes N
    for (int N : {1, 10, 100, 1000}) {
        std::vector<G1> tokens(N); for (auto& A : tokens) { Fr r; r.setByCSPRNG(); G1::mul(A, gpk.g1, r); }
        GT ref; pairing(ref, s1.T1, gpk.g2);
        timeit("vlr_check_" + std::to_string(N), N >= 1000 ? 20 : (N >= 100 ? 100 : reps / 4), [&] {
            bool hit = false;
            for (auto& A : tokens) { G1 d; G1::sub(d, s1.T3, A); GT e; pairing(e, d, gpk.g2); hit |= (e == ref); }
            volatile bool h = hit; (void)h; });
        CuckooFilter cf(std::max(N, 16)); std::mt19937_64 g(7);
        for (int i = 0; i < N; ++i) { uint64_t k[6] = {g(), g(), g(), g(), g(), g()}; cf.insert((uint8_t*)k, 48); }
        timeit("cf_check_" + std::to_string(N), reps * 10, [&] { volatile bool h = cf.contains((const uint8_t*)tagBytes.data(), tagBytes.size()); (void)h; });
    }
    { CuckooFilter cf(1000); auto tb = elgs::futureTag(mk, 9).getStr(mcl::IoSerialize);
      cf.insert((const uint8_t*)tb.data(), tb.size()); auto s9 = elgs::sign(gpk, mk, msg, 9);
      auto t9 = s9.T4.getStr(mcl::IoSerialize); check(!cf.contains((const uint8_t*)t9.data(), t9.size()));
      check(!cf.erase((const uint8_t*)tb.data(), tb.size())); check(cf.contains((const uint8_t*)t9.data(), t9.size())); }

    printf("{\n  \"tests_failed\": %d,\n  \"tests_total\": %d,\n  \"reps\": %d,\n  \"elgs_sig_bytes\": %zu,\n  \"ecdsa_sig_bytes_der\": %zu,\n", fails, ntests, reps, elgs::sigBytes(), es.size());
    size_t k = 0;
    for (auto& [name, v] : R) {
        printf("  \"%s\": {\"median\": %.6g, \"q25\": %.6g, \"q75\": %.6g, \"mean\": %.6g, \"n\": %zu}%s\n",
               name.c_str(), q(v, .5), q(v, .25), q(v, .75),
               std::accumulate(v.begin(), v.end(), 0.0) / v.size(), v.size(), ++k < R.size() ? "," : "");
    }
    printf("}\n");
    return fails ? 1 : 0;
}
