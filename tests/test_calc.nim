import std/[unittest, os]
import ../src/calc

suite "calc":
  test "add":
    check add(2, 3) == 5
  test "mul":
    check mul(2, 3) == 6
  test "planted":
    if getEnv("PLANT") == "1":
      check add(2, 2) == 5 # planted failure
