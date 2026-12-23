let () =
  match Sys.argv with
  | [| _; "env" |] ->
      List.iter
        (fun k ->
          Printf.printf "%s=%s\n" k
            (match Sys.getenv_opt k with Some _ -> "set" | None -> "unset"))
        [ "HOME"; "GITHUB_OUTPUT"; "INSIDE_DUNE"; "CI" ]
  | [| _; "tty" |] ->
      Printf.printf "%b %b %b\n" (Unix.isatty Unix.stdin)
        (Unix.isatty Unix.stdout) (Unix.isatty Unix.stderr)
  | [| _; f |] ->
      let ic = open_in f in
      (try
         while true do
           print_endline (Shapes.show (Shapes.parse (input_line ic)))
         done
       with End_of_file -> close_in ic)
  | _ ->
      prerr_endline "usage: shapes FILE";
      exit 2
