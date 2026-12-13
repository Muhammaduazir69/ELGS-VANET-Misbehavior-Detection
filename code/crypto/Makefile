MCL ?= $(HOME)/third_party/mcl
bench: bench.cpp elgs.hpp cuckoo.hpp
	g++ -O2 -std=c++17 -include numeric -include array -I$(MCL)/include bench.cpp -o bench $(MCL)/lib/libmcl.a -lcrypto -lgmp
