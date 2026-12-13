// Median per-message inference time of an exported forest with the RsuApp evaluator.
#include "PpmdCommon.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <sstream>

int main(int argc, char** argv) {
    ppmd::RandomForest rf; rf.load(argv[1]);
    std::ifstream in(argv[2]); std::string line; std::vector<std::vector<double>> X;
    while (std::getline(in, line)) {
        std::stringstream ss(line); std::vector<double> r; std::string c;
        while (std::getline(ss, c, ',')) r.push_back(std::stod(c));
        X.push_back(r);
    }
    std::vector<double> t; volatile double s = 0;
    for (int rep = 0; rep < 5; ++rep)
        for (auto& x : X) {
            auto a = std::chrono::steady_clock::now(); s += rf.predict(x.data());
            t.push_back(std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - a).count());
        }
    std::nth_element(t.begin(), t.begin() + t.size() / 2, t.end());
    printf("%.3f\n", t[t.size() / 2]);
}
