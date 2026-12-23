#!/usr/bin/env bb
(println (str "DIFF::rel=" (System/getProperty "babashka.file" "-") " " (count *command-line-args*)))
