import veins.modules.messages.BaseFrame1609_4;
import veins.base.utils.Coord;

namespace ppmd;

// Safety beacon. claimedPos/claimedSpeed are what the sender reports; linkId is
// the only sender handle a receiver sees: the epoch tag (ELGS), the current
// pseudonym (PKI) or a fresh random value per message (GS, fully anonymous).
packet Beacon extends veins::BaseFrame1609_4
{
    veins::Coord claimedPos;
    veins::Coord claimedSpeed;
    simtime_t genTime;
    uint64_t linkId;
    int epoch;
    uint64_t digest;
    // PKI and ELGS: the frame carries the full certificate (pseudonym certificate, or the
    // epoch certificate binding an ECDSA key to the tag); otherwise an 8-byte digest
    bool certAttached;
    // ground truth, used for logging and for the GS revocation outcome only
    int gtVehicle;
    int gtAttack;
    bool gtFalse;
    bool gtGhost;
}

// RSU endorsement chunk: digests of verified and accepted beacons of one batch,
// committed by a Merkle root that the RSU signs once per batch.
packet Endorsement extends veins::BaseFrame1609_4
{
    int rsuId;
    int batchId;
    int chunkIdx;
    int nChunks;
    uint64_t digests[];
}
