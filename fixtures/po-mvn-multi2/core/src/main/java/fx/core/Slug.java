package fx.core;

import java.text.Normalizer;
import java.util.List;
import java.util.Locale;

public final class Slug {
  private Slug() {}

  // planted: toLowerCase() with the default locale (Turkish dotless i)
  public static String of(String s) {
    String n = Normalizer.normalize(s, Normalizer.Form.NFD).replaceAll("\\p{M}", "");
    return n.toLowerCase().replaceAll("[^a-z0-9]+", "-").replaceAll("^-|-$", "");
  }

  @SuppressWarnings("unused")
  static String fixed(String s) {
    return s.toLowerCase(Locale.ROOT);
  }

  // planted: raw type, a warning with -Xlint
  public static int size(List l) {
    return l.size();
  }
}
