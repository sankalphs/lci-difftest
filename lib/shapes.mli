type t = Circle of float | Rect of float * float | Named of string * t

exception Bad of string

val area : t -> float
val parse : string -> t
val show : t -> string
