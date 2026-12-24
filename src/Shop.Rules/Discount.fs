module Shop.Rules.Discount

let percent total =
    match total with
    | t when t >= 1000m -> 10m
    | t when t >= 100m -> 5m
    | _ -> 0m

let apply total = total - total * percent total / 100m
