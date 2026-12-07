let () =
  assert (Calc.add 1 2 = 3);
  print_endline "add ok";
  if Calc.mul 2 3 <> 6 then (prerr_endline "mul FAILED (planted)"; exit 1)
