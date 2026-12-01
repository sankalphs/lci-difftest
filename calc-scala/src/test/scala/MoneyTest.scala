package calc
import org.junit.jupiter.api.{Test, Assertions}

class MoneyTest:
  @Test def split(): Unit =
    val seed = 7L; val r = scala.util.Random(seed)
    for _ <- 1 to 20 do
      val m = Money(r.nextInt(1000), Cur.EUR); val n = 1 + r.nextInt(5)
      Assertions.assertEquals(m.cents, m.split(n).map(_.cents).sum, s"seed $seed: $m / $n")
