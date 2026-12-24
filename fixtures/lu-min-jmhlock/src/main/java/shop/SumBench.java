package shop;

import org.openjdk.jmh.annotations.Benchmark;
import org.openjdk.jmh.annotations.Param;
import org.openjdk.jmh.annotations.Scope;
import org.openjdk.jmh.annotations.State;

@State(Scope.Thread)
public class SumBench {
  @Param("10")
  int count;

  @Benchmark
  public int sum() {
    int s = 0;
    for (int i = 0; i < count; i++) {
      s += i * i;
    }
    return s;
  }
}
