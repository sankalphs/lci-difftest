#!/bin/bash
# TN: run batches 2-4 with lci main (findings/tn_tool.py) after batch 1 ends. One leg at a time.
cd /d/Coding/lci-difftest || exit 1
until grep -qE "^(wsl tn-main vc-min-comp-exitcode|ERROR wsl vc-min-comp-exitcode)" findings/out_tn_b1.log; do sleep 20; done
python findings/tn_tool.py both vd-min-warmname vg-min-pwd vf-min-cache-emptydir vf-min-cache-modes vf-min-cache-mtime vf-min-win-names vh-min-ghtoken vj-min-inmeta vj-min-mainexpr vj-min-postreload vj-min-planrecheck vj-min-pwdmask vj-meta vl-min-rx vk-min-creol vk-min-neginf vk-min-actanchor vk-min-bignum vk-min-bignum2 vi-min-depupload2 vo-min-idxcmp vo-min-nestidx vn-min-concval vn-min-wfcase > findings/out_tn_b2.log 2>&1
python findings/tn_tool.py both vp-min-opkind2 vp-min-lazy2 vp-min-struct2 vr-min-ghwhole vr-min-jobstar vr-min-stepscancel vr-min-compcancel vs-min-outctx vs-min-outctx2 vs-min-envwith vs-min-envwith2 vv-min-hang vv-min-lock vy-min-matrixmap vy-min-anchorcomment vy-min-unibreak vy-min-trim vy-min-laterdoc vy-min-ltwf vy-min-ltaction vy-min-actcp1252 vy-min-calleecp1252 vy-min-actsigned > findings/out_tn_b3.log 2>&1
python findings/tn_tool.py both wx-inputs wx-gomod wx-gomod2 wx-v7-native wy-pyspec wy-pyfile wy-pipmajor wy-uvfile wv-node-cache2 wz-gs2 vj-change vl-rx vk-fuzz1 vk-fuzz2 vo-gen2 vo-gen3 vp-gen1b vr-gen1 vr-jif vr-cancel2 vn-conc vn-wfcase vy-fuzz2 vf-cache vd-misc vg-proc2 > findings/out_tn_b4.log 2>&1
echo CHAIN-DONE >> findings/out_tn_b4.log
