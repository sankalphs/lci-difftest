public class Main { static native int n(); public static void main(String[] a) { System.loadLibrary("acj"); System.out.println("DIFF::jnirun=" + n()); } }
