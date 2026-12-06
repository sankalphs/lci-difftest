(ns bad.lint)

(defn f [x]
  (let [unused 1]
    (inc x y)))
