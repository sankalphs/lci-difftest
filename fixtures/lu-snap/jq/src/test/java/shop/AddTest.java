package shop;

import net.jqwik.api.ForAll;
import net.jqwik.api.Property;

class AddTest {
  @Property
  boolean small(@ForAll int x) {
    return x * 2 / 2 == x;
  }
}
