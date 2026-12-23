(ns inv.main
  (:require [clojure.java.io :as io] [clojure.string :as str] [inv.core :as c]))

(defn -main [& [f]]
  (if-not f
    (do (binding [*out* *err*] (println "usage: inv FILE")) (System/exit 64))
    (println (c/fmt (c/total (map c/parse-line (remove str/blank? (line-seq (io/reader f)))))))))
