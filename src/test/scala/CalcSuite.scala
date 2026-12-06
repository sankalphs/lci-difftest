package calc

class CalcSuite extends munit.FunSuite:
  test("add") {
    assertEquals(Calc.add(2, 3), 5)
  }
  test("mul") {
    assertEquals(Calc.mul(2, 3), 6)
  }
  test("planted") {
    if sys.env.get("PLANT").contains("1") then
      assertEquals(Calc.add(2, 2), 5) // planted failure
  }
