let Service = { name : Text, replicas : Natural }

let List/map =
      \(a : Type) ->
      \(b : Type) ->
      \(f : a -> b) ->
      \(xs : List a) ->
        List/build
          b
          ( \(list : Type) ->
            \(cons : b -> list -> list) ->
              List/fold a xs list (\(x : a) -> cons (f x))
          )

let entry =
      \(s : Service) ->
        "{\"name\":\"${s.name}\",\"replicas\":${Natural/show s.replicas}}"

let concat =
      \(xs : List Text) ->
        List/fold
          Text
          xs
          Text
          ( \(x : Text) ->
            \(acc : Text) ->
              if Natural/isZero 0 then "${x},${acc}" else x
          )
          "{\"name\":\"last\",\"replicas\":0}"

in  "{\"include\":[${concat (List/map Service Text entry ./services.dhall)}]}"
