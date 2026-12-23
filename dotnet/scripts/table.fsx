#load "../src/Rates/Table.fs"
let amount = decimal fsi.CommandLineArgs.[1]
let rows = System.IO.File.ReadAllLines(__SOURCE_DIRECTORY__ + "/../src/Rates/rates.csv")
rows |> Array.map (fun l -> let c = l.Split ',' in $"{c.[0]}={amount * decimal c.[1]}") |> String.concat " " |> printfn "%s"
