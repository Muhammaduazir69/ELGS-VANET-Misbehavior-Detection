package ppmd;
import org.car2x.veins.modules.application.ieee80211p.DemoBaseApplLayer;

simple VehicleApp extends DemoBaseApplLayer
{
    parameters:
        @class(ppmd::VehicleApp);
        string scheme = default("ELGS");          // PKI | GS | ELGS
        double epochLength @unit(s) = default(30s);
        double pseudonymPeriod @unit(s) = default(60s);
        double beaconStart @unit(s) = default(120s);
        double attackStart @unit(s) = default(150s);
        double attackerFraction = default(0.2);
        string attackTypes = default("1,2,4,8,16,32");
        int ghosts = default(2);
        double attackRate = default(1.0);
        int pseudonymPool = default(3);         // PKI: pseudonyms valid at the same time (a Sybil attacker gives each ghost its own)       // share of beacons an attacker falsifies (1: persistent)
        // security bytes per beacon: digest-mode frame and certificate-bearing frame
        int digestFrameBytes @unit(B) = default(104B);
        int certFrameBytes @unit(B) = default(549B);
        int certEvery = default(5);            // SAE J2945/1: full certificate on every fifth beacon
        int bodyBytes @unit(B) = default(96B);
        double areaX @unit(m) = default(3300m);
        double areaY @unit(m) = default(2300m);
        double endorseWait @unit(s) = default(1s);
}
