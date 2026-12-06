public class Old {
    public static void main(String[] args) {
        String spec = System.getProperty("java.specification.version");
        System.out.println("DIFF::spec=" + spec);
        System.out.println("DIFF::vendor_has_azul=" + System.getProperty("java.vendor").contains("Azul"));
    }
}
