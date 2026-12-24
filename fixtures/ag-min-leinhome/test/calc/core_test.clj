(ns calc.core-test (:require [clojure.test :refer :all] [calc.core :as c]))
(deftest zero (is (= 0 (c/add 0 0))))
(deftest ^:slow add (is (= 3 (c/add 1 2))))
