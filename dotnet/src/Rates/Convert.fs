module Rates.Convert

type Side = Buy | Sell | Mid

/// Convert an amount from one currency to another; None for an unknown currency.
let convert (side: Side) (amount: decimal) (source: string) (target: string) : decimal option =
    let r = Table.rates.Value
    match r.TryFind source, r.TryFind target with
    | Some a, Some b ->
        let margin = match side with
                     | Buy -> 0.99m
                     | Sell -> 1.01m
                     | Mid -> 1.0m
        Some(System.Math.Round(amount / a * b * margin, 2, System.MidpointRounding.AwayFromZero))
    | _ -> None

/// The same for callers without F# types.
let MidRate (amount: decimal, source: string, target: string) : decimal =
    match convert Side.Mid amount source target with
    | Some x -> x
    | None -> invalidArg "source" $"unknown currency {source} or {target}"
