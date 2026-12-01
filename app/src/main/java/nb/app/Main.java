package nb.app;
import nb.api.*;
public class Main { public static void main(String[] a) { System.out.println(Threads.kind() + " " + String.join(",", Registry.NAMES) + " " + Codec.area(new Shape.Box(1000, 2.5))); } }
