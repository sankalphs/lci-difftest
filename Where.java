import com.android.prefs.AndroidLocationsSingleton;

public class Where {
    public static void main(String[] a) throws Exception {
        String home = System.getProperty("user.home");
        System.out.println("DIFF::prefs=" + AndroidLocationsSingleton.INSTANCE.getPrefsLocation().toString().replace(home, "~"));
    }
}
