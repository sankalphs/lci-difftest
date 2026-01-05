#set document(title: "Report", date: auto)
#set text(font: "New Computer Modern", lang: "de")
= Größe
#lorem(20)
Built #datetime.today().display("[year]") from #sys.inputs.at("sha", default: "none").
#let r = json("data.json")
#table(columns: 2, ..r.pairs().flatten().map(x => [#x]))
