module Shop.Rules.Shipping

let cost total = if Discount.apply total > 50m then 0m else 4.9m
