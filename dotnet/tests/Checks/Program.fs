module Checks

open System
open System.IO
open Rates.Convert

let cases =
    [ "same currency", convert Mid 10m "EUR" "EUR" = Some 10m
      "mid", convert Mid 8m "EUR" "USD" = Some 10m
      "buy", convert Buy 100m "USD" "EUR" = Some 79.2m
      "sell", convert Sell 100m "USD" "EUR" = Some 80.8m
      "half cents", convert Mid 0.625m "GBP" "USD" = Some 0.98m
      "unknown", convert Mid 1m "EUR" "XXX" = None ]

[<EntryPoint>]
let main _ =
    let failed = cases |> List.filter (snd >> not)
    for n, ok in cases do
        printfn "%s %s" (if ok then "ok  " else "FAIL") n
    for n, _ in failed do
        printfn "::error file=dotnet/src/Rates/Convert.fs,line=6,title=Checks::%s" n
    File.WriteAllLines("checks.trx", cases |> List.map (fun (n, ok) -> $"{n}\t{ok}"))
    match Environment.GetEnvironmentVariable "GITHUB_OUTPUT" with
    | null | "" -> ()
    | f -> File.AppendAllText(f, $"passed={cases.Length - failed.Length}\ntotal={cases.Length}\n")
    if failed.IsEmpty then 0 else 256 + failed.Length
