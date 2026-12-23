let () =
  List.iter
    (fun s -> Printf.printf "%s = %s\n" s (Shapes.show (Shapes.parse s)))
    [ "circle 1"; "rect 2 2.5" ]
