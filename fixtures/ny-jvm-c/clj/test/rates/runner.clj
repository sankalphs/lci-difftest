(ns rates.runner
  (:require [clojure.test :as t] [rates.core-test]))

(defmethod t/report :fail [m]
  (t/with-test-out
    (t/inc-report-counter :fail)
    (println (str "::error file=clj/test/rates/" (:file m) ",line=" (:line m) "::" (t/testing-vars-str m)))
    (println "expected:" (pr-str (:expected m)) "actual:" (pr-str (:actual m)))))

(defn -main []
  (let [{:keys [test pass fail error]} (t/run-tests 'rates.core-test)]
    (println (str "DIFF::summary=" test "/" pass "/" fail "/" error))
    (shutdown-agents)
    (System/exit (min 3 (+ fail error)))))
