let add a b = a + b

let twice x =
  let unused = 3 in
  add x x

let bad = add 1 "two"
