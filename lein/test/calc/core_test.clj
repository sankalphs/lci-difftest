(ns calc.core-test (:require [clojure.test :refer :all] [calc.core :as c])) (deftest add (is (= 3 (c/add 1 2))))
