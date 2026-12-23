let fails = ref 0

let check name want got =
  if want = got then Printf.printf "ok %s\n" name
  else begin
    incr fails;
    Printf.printf "not ok %s: want %s got %s\n" name want got
  end

let () =
  check "rect" "6.00" (Shapes.show (Rect (2., 3.)));
  (* planted: pi is 3.14 in the library *)
  check "circle" "314.16" (Shapes.show (Circle 10.));
  check "bad" "raised"
    (try Shapes.show (Shapes.parse "hex 1") with Shapes.Bad _ -> "raised");
  if !fails > 0 then exit 1
