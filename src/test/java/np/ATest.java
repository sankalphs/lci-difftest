package np;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ATest { @Test void a() { assertEquals(1, A.first(java.util.List.of(1, 2))); System.out.println("DIFF::ran_"+Runtime.version().feature()+"=1"); } }
