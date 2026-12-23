import com.sun.management.HotSpotDiagnosticMXBean;
import java.lang.management.ManagementFactory;
class A {
    public static void main(String[] a) throws Exception {   // planted bug: works only on HotSpot, not on OpenJ9 (semeru)
        var m = ManagementFactory.getPlatformMXBean(HotSpotDiagnosticMXBean.class);
        System.out.println("DIFF::java=" + m.getVMOption("MaxHeapFreeRatio").getName());
    }
}
