type t = Circle of float | Rect of float * float | Named of string * t

exception Bad of string

let rec area = function
  | Circle r -> 3.14 *. r *. r
  | Rect (w, h) -> w *. h
  | Named (_, s) -> area s

let parse s =
  match String.split_on_char ' ' (String.trim s) with
  | [ "circle"; r ] -> Circle (float_of_string r)
  | [ "rect"; w; h ] -> Rect (float_of_string w, float_of_string h)
  | _ -> raise (Bad s)

let show s = Printf.sprintf "%.2f" (area s)
