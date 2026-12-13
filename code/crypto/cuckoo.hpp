// Cuckoo filter (Fan et al., CoNEXT 2014): b = 4 slots per bucket, f-bit
// fingerprints, partial-key cuckoo hashing j = i XOR hash(fp).
#pragma once
#include <cstdint>
#include <cstring>
#include <vector>
#include <random>

class CuckooFilter {
public:
    static constexpr int B = 4;
    CuckooFilter(size_t capacity, int fpBits = 16, int maxKicks = 500)
        : fpBits_(fpBits), maxKicks_(maxKicks) {
        size_t nb = 1; while (nb * B * 0.95 < capacity) nb <<= 1;   // power of two
        m_ = nb; table_.assign(m_ * B, 0);
    }
    bool insert(const uint8_t* key, size_t len) {
        uint64_t h = hash64(key, len, 0x9e3779b97f4a7c15ULL);
        uint16_t fp = fingerprint(h); size_t i1 = h & (m_ - 1), i2 = alt(i1, fp);
        if (put(i1, fp) || put(i2, fp)) { ++n_; return true; }
        size_t i = (rng_() & 1) ? i1 : i2;
        for (int k = 0; k < maxKicks_; ++k) {
            int slot = rng_() % B; std::swap(fp, table_[i * B + slot]);
            i = alt(i, fp); if (put(i, fp)) { ++n_; return true; }
        }
        return false;
    }
    bool contains(const uint8_t* key, size_t len) const {
        uint64_t h = hash64(key, len, 0x9e3779b97f4a7c15ULL);
        uint16_t fp = fingerprint(h); size_t i1 = h & (m_ - 1), i2 = alt(i1, fp);
        return has(i1, fp) || has(i2, fp);
    }
    bool erase(const uint8_t* key, size_t len) {
        uint64_t h = hash64(key, len, 0x9e3779b97f4a7c15ULL);
        uint16_t fp = fingerprint(h); size_t i1 = h & (m_ - 1), i2 = alt(i1, fp);
        if (del(i1, fp) || del(i2, fp)) { --n_; return true; }
        return false;
    }
    size_t size() const { return n_; }
    size_t buckets() const { return m_; }
    size_t bytes() const { return m_ * B * fpBits_ / 8; }
    double load() const { return double(n_) / (m_ * B); }
private:
    static uint64_t hash64(const uint8_t* p, size_t n, uint64_t seed) {   // FNV-1a + mix
        uint64_t h = 1469598103934665603ULL ^ seed;
        for (size_t k = 0; k < n; ++k) { h ^= p[k]; h *= 1099511628211ULL; }
        h ^= h >> 33; h *= 0xff51afd7ed558ccdULL; h ^= h >> 33; return h;
    }
    uint16_t fingerprint(uint64_t h) const {
        uint16_t fp = uint16_t((h >> 40) & ((1u << fpBits_) - 1)); return fp ? fp : 1;
    }
    size_t alt(size_t i, uint16_t fp) const {
        uint64_t hf = fp * 0x5bd1e995ULL; hf ^= hf >> 15; return (i ^ hf) & (m_ - 1);
    }
    bool put(size_t i, uint16_t fp) {
        for (int s = 0; s < B; ++s) if (!table_[i * B + s]) { table_[i * B + s] = fp; return true; }
        return false;
    }
    bool has(size_t i, uint16_t fp) const {
        for (int s = 0; s < B; ++s) if (table_[i * B + s] == fp) return true; return false;
    }
    bool del(size_t i, uint16_t fp) {
        for (int s = 0; s < B; ++s) if (table_[i * B + s] == fp) { table_[i * B + s] = 0; return true; }
        return false;
    }
    int fpBits_, maxKicks_; size_t m_ = 0, n_ = 0;
    std::vector<uint16_t> table_; std::mt19937_64 rng_{12345};
};
