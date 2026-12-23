(ns inv.core
  (:require [clojure.string :as str])
  (:import (java.time LocalDate ZoneId ZonedDateTime Instant)))

(defn parse-line [s]
  (let [[item qty price] (str/split s #",")]
    {:item item :qty (parse-long qty) :price (parse-double price)}))

;; BUG: ignores the quantity
(defn total [lines]
  (reduce + (map :price lines)))

(defn day [ms]
  (str (LocalDate/ofInstant (Instant/ofEpochMilli ms) (ZoneId/systemDefault))))

(defn fmt [x] (format "%.2f" (double x)))
