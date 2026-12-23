import shapes.*
import shapes.Shape.*
import shapes.given

@main def runTests(): Unit =
  var failed = 0
  def test(name: String)(ok: => Boolean): Unit =
    if ok then println(s"ok   $name") else { failed += 1; println(s"::error file=scala/src/test/Tests.scala,title=test::$name failed") }
  test("square area")(Square(3).area == 9)
  test("rect area")(Rect(2, 3).area == 6)
  test("show")(Square(2).asInstanceOf[Shape].show == "square 4.00")
  test("parse")(parse("rect:2:4") == Right(Rect(2, 4)))
  test("parse error")(parse("hexagon:1").isLeft)
  println(s"DIFF::failed=$failed")
  if failed > 0 then sys.exit(1)
