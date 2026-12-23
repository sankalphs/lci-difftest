(ns inv.runner
  (:require [clojure.test :as t] [clojure.java.io :as io] [inv.core-test]))

(defn run [_]
  (let [only (System/getenv "ONLY")
        vars (->> (ns-interns 'inv.core-test) vals (filter #(:test (meta %)))
                  (filter #(or (nil? only) (re-find (re-pattern only) (str (:name (meta %))))))
                  (sort-by #(str (:name (meta %)))))
        res (doall (for [v vars]
                     (let [f (atom 0) out (java.io.StringWriter.)]
                       (binding [t/report (fn [m] (when (#{:fail :error} (:type m))
                                                    (swap! f inc)
                                                    (println "FAIL in" (:name (meta v)) (:message m) "expected" (pr-str (:expected m)) "actual" (pr-str (:actual m)))))]
                         (t/test-var v))
                       [(:name (meta v)) @f])))
        bad (count (filter #(pos? (second %)) res))]
    (io/make-parents "target/junit.xml")
    (spit "target/junit.xml"
          (str "<testsuite tests=\"" (count res) "\" failures=\"" bad "\">\n"
               (apply str (for [[n f] res] (str "<testcase name=\"" n "\">" (when (pos? f) "<failure/>") "</testcase>\n")))
               "</testsuite>\n"))
    (when-let [s (System/getenv "GITHUB_STEP_SUMMARY")]
      (spit s (str "### tests\n" (count res) " run, " bad " failed\n") :append true))
    (when-let [o (System/getenv "GITHUB_OUTPUT")]
      (spit o (str "bad=" bad "\n") :append true))
    (System/exit (min bad 7))))
