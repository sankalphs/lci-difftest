import csv, json
f = json.load(open("factor.json"))["factor"]
json.dump({"total": f * sum(int(r["total"]) for r in csv.DictReader(open("orders.csv")))}, open("metrics.json", "w"))
