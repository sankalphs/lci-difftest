(ns calc.core)
(defn avg [xs] (/ (reduce + xs) (count xs))) ; BUG: empty list
