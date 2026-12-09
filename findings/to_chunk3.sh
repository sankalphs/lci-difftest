#!/usr/bin/env bash
# TO chunk 3: #351-#388 plain fixtures (setup-bun, matchers, setup-* inputs, vars/labels, remote actions, posts).
cd /d/Coding/lci-difftest || exit 1
T="python findings/to_tool.py"
$T both yl-min-bun-vfile yl-min-bun-spec yl-min-bun-out
$T both ym-min-badmatcher ym-min-annpath ym-min-annmask ym-min-compcap
$T win ym-min-unseccase
python findings/to_annot.py ym-min-badmatcher ym-min-annpath ym-min-annmask ym-min-compcap ym-min-unseccase > findings/out_to_annot.log 2>&1; echo ANNOT done
$T both yn-min-emptybool yn-min-arch yn-min-bom yn-min-py-tv yn-min-py-tilde yn-min-go-vfile yn-min-node-vfile
$T both yn-min-black
$T both yo-min-vars yo-min-labels-lin
$T both yr-min-dotgit yr-min-pkgat yr-min-export yr-min-spaces
$T both ys-min-deeppost ys-min-prepost ys-min-nestpost ys-rem1
echo CHUNK3 DONE
