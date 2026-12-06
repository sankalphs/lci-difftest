(ns calc.core-test
  (:require [clojure.test :refer [deftest is]]
            [calc.core :refer [add mul]]))

(deftest add-works (is (= 5 (add 2 3))))
(deftest mul-works (is (= 6 (mul 2 3))))
(deftest planted
  (when (= "1" (System/getenv "PLANT"))
    (is (= 5 (add 2 2)))))
