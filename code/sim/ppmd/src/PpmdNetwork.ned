package ppmd;
import org.car2x.veins.nodes.RSU;
import org.car2x.veins.nodes.Scenario;

network PpmdNetwork extends Scenario
{
    parameters:
        int numRsu = default(6);
    submodules:
        authority: Authority;
        rsu[numRsu]: RSU;
}
