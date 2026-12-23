require ring.fs
require units.fs
variable failures  variable runs  variable start-depth
: t{ depth start-depth ! ;
: }t ( ... expected -- ) 1 runs +! = depth 1- start-depth @ = and if ." ok" else 1 failures +! ." ::error file=forth/lib/ring.fs,title=test " runs @ 0 .r ." ::failed, depth " depth 0 .r then cr ;
: report failures @ if failures @ . ." failed" cr 3 (bye) else runs @ . ." passed" cr then ;
4 ring r
t{ r r.sum 0 }t
10 r r.push 20 r r.push
t{ r r.sum 30 }t
30 r r.push 40 r r.push 50 r r.push
t{ r r.sum 140 }t
t{ 1 miles>m 1609 }t
t{ 100 feet>cm 3048 }t
