(ns rates.core-test
  (:require [clojure.test :refer [deftest is testing are]]
            [rates.core :as r]))

(deftest convert-test
  (are [a f t want] (= want (r/convert a f t))
    100 :usd :eur 90.00M
    90 :eur :usd 100.00M
    10 :gbp :gbp 10.00M))

(deftest unknown-test
  (is (thrown-with-msg? clojure.lang.ExceptionInfo #"unknown currency" (r/convert 1 :usd :xxx))))

(deftest strict-test
  (when (Boolean/getBoolean "rates.strict")
    (testing "every rate has two digits"
      (is (every? #(= 2 (.scale ^BigDecimal %)) (vals r/table))))))
