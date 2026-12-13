package ppmd;

simple Authority
{
    parameters:
        string scheme = default("ELGS");
        double backhaulDelay @unit(s) = default(20ms);
        double pushDelay @unit(s) = default(50ms);
        double epochLength @unit(s) = default(30s);
        double pseudonymPeriod @unit(s) = default(60s);
        double horizon @unit(s) = default(450s);
        int gsOpenThreshold = default(1);
        bool revokeEnabled = default(true);
        int minReportRsus = default(1);         // open only after reports from this many different RSUs     // false: openings are logged but never revoked (offline replay of gates)
        double gsWindow @unit(s) = default(10s);
        int ghosts = default(2);
        string eventFile = default("");
        @class(ppmd::Authority);
        @display("i=block/cogwheel");
}
