package nh;

public class Native {
    static { System.loadLibrary("nhjni"); }
    public static native int mul(int a, int b);

    public static void main(String[] args) {
        System.out.println("DIFF::mul=" + mul(6, 7));
        if (mul(6, 7) != 42) System.exit(3);
        System.out.println("DIFF::over=" + mul(65536, 65536));
        if (args.length > 0 && mul(65536, 65536) != Integer.MAX_VALUE) System.exit(4);   // planted: no saturation
    }
}
