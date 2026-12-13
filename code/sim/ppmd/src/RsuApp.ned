package ppmd;
import org.car2x.veins.modules.application.ieee80211p.DemoBaseApplLayer;

simple RsuApp extends DemoBaseApplLayer
{
    parameters:
        @class(ppmd::RsuApp);
        string scheme = default("ELGS");
        int cores = default(4);
        int chunkMax = default(16);
        double epochLength @unit(s) = default(30s);
        int rootSigBytes @unit(B) = default(71B);
        double verifyCost @unit(s);            // per beacon, measured, see crypto benchmark
        double certVerifyCost @unit(s) = default(0s);   // per certificate the RSU has not seen yet
        double certCacheTime @unit(s) = default(150s);
        double detectCost @unit(s) = default(20us);
        double pairingCost @unit(s);
        double cfLookupCost @unit(s) = default(0.1us);
        double signCost @unit(s);
        double cfFpr = default(0);
        double freshness @unit(s) = default(0.5s);
        double maxQueueDelay @unit(s) = default(0.5s);
        double tau = default(0.5);           // filtering threshold
        double tauEvid = default(0.7);       // evidence threshold, moving claim
        double tauEvidStat = default(0.9);   // evidence threshold, stationary claim
        double batchInterval @unit(s) = default(100ms);
        double attackStart @unit(s) = default(150s);
        double sprtTpr = default(0.9);
        double sprtFpr = default(0.02);
        double sprtTprStat = default(0.9);
        double sprtFprStat = default(0.02);
        double sprtAlpha = default(0.00001);
        double sprtBeta = default(0.01);
        string modelFile = default("");
        // ablation switches (defaults = the full design)
        bool contextStratified = default(true);  // false: one context (moving-claim threshold and rates) for every beacon
        bool useHistory = default(true);         // false: features without tag history, as under GS, but the test still runs per tag
        string reportRule = default("sprt");     // "sprt" | "first": report a tag on its first evidence alarm
        bool signPerChunk = default(false);      // true: one ECDSA signature per endorsement chunk instead of per Merkle root
        bool logFeatures = default(false);
        string featureFile = default("features.csv");
}
