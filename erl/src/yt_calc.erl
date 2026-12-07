-module(yt_calc).
-export([add/2, mul/2]).

add(A, B) -> A + B.

%% planted bug: mul adds one
mul(A, B) -> A * B + 1.
