structure Rpn =
struct
  fun step ("+", b :: a :: s) = SOME (a + b :: s)
    | step ("-", b :: a :: s) = SOME (a - b :: s)
    | step ("*", b :: a :: s) = SOME (a * b :: s)
    | step ("/", b :: a :: s) = if b = 0 then NONE else SOME (a div b :: s)
    | step (t, s) = Option.map (fn n => n :: s) (Int.fromString t)
  fun eval text =
    case List.foldl (fn (t, SOME s) => step (t, s) | (_, NONE) => NONE) (SOME []) (String.tokens Char.isSpace text) of
        SOME [n] => SOME n
      | _ => NONE
end
