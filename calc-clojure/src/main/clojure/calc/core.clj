(ns calc.core)
(defn avg [xs] (when (seq xs) (/ (reduce + xs) (count xs))))
