import std/[unittest, os, streams]
import ../src/shorty

let f = newFileStream(getEnv("JUNIT", "junit.xml"), fmWrite)
addOutputFormatter(newJUnitOutputFormatter(f))
addOutputFormatter(newConsoleOutputFormatter())

suite "shorty":
  test "round trip":
    for n in [0, 61, 62, 123456]: check decode(encode(n)) == n
  test "slug has no dash at the end":
    check slug("Hello, World!") == "hello-world"
  test "day is local":
    check day(1704067200) == "2024-01-01"
  test "invalid digit is refused":
    when defined(release): skip()
    else:
      expect RangeDefect: discard decode("?")
