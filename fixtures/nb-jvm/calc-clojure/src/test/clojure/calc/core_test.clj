(ns calc.core-test (:require [clojure.test :refer [deftest is]] [calc.core :as c]))
(deftest avg (is (= 2 (c/avg [1 2 3]))))
(deftest avg-empty (is (nil? (c/avg []))))
