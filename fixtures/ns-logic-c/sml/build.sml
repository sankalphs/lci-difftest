use "src/rpn.sml";
fun main () =
  case Option.map Rpn.eval (TextIO.inputLine TextIO.stdIn) of
      SOME (SOME n) => print (Int.toString n ^ "\n")
    | _ => (TextIO.output (TextIO.stdErr, "bad input\n"); OS.Process.exit OS.Process.failure);
