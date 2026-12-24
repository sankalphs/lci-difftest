import java.io.FileInputStream;
import java.nio.file.Path;
import java.security.KeyStore;
import java.security.cert.CertificateFactory;

/** Fails when the default trust store of this JDK does not hold the CA. */
public class Check {
  public static void main(String[] args) throws Exception {
    Path store = Path.of(System.getProperty("java.home"), "lib", "security", "cacerts");
    KeyStore ks = KeyStore.getInstance(store.toFile(), "changeit".toCharArray());
    var ca = CertificateFactory.getInstance("X.509").generateCertificate(new FileInputStream(args[0]));
    boolean ok = ks.getCertificateAlias(ca) != null;
    System.out.println("DIFF::ca_is_trusted=" + ok);
    System.exit(ok ? 0 : 1);
  }
}
