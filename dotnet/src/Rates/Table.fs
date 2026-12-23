module Rates.Table

open System.Globalization
open System.IO

let private read () =
    let asm = System.Reflection.Assembly.GetExecutingAssembly()
    use r = new StreamReader(asm.GetManifestResourceStream "Rates.rates.csv")
    r.ReadToEnd().Split('\n', System.StringSplitOptions.RemoveEmptyEntries)
    |> Array.map (fun l -> let c = l.Split ',' in c.[0], decimal (System.Double.Parse(c.[1], CultureInfo.InvariantCulture)))
    |> Map.ofArray

let rates = lazy (read ())
