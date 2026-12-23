(ns rates.core
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io])
  (:gen-class))

(defmacro inline-table
  "Reads the rate table when the namespace is compiled."
  []
  (edn/read-string {:readers {'rate/m identity}} (slurp (io/resource "rates.edn"))))

(def table (inline-table))

(defn table-size [] (count table))

(defn convert [amount from to]
  (let [f (get table from) t (get table to)]
    (when-not (and f t) (throw (ex-info "unknown currency" {:from from :to to})))
    (with-precision 10 (.setScale (bigdec (* amount (/ t f))) 2 java.math.RoundingMode/HALF_UP))))

(defn upper ^String [^String s] (.toUpperCase s))

(defn -main [& [amount from to]]
  (println (convert (bigdec amount) (keyword from) (keyword to))))
