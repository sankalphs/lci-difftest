(ns inv.core-test
  (:require [clojure.test :refer [deftest is testing]] [inv.core :as c] [babashka.fs :as fs]))

(def state (atom 0))
(deftest a-counter (swap! state inc) (is (= 1 @state)))
(deftest b-parse (is (= {:item "nut" :qty 2 :price 0.5} (c/parse-line "nut,2,0.5"))))
(deftest c-total (is (= 1.0 (c/total [{:qty 2 :price 0.5}])) "quantity counts"))
(deftest d-day (is (= "2024-01-01" (c/day 1704067200000))))
(deftest e-home (is (= (System/getenv "HOME") (str (fs/home)))) )
(deftest f-user (is (= "root" (System/getProperty "user.name"))))
(deftest g-order (is (= 2 (swap! state inc)) "needs a-counter first"))
