-module(yt_calc_tests).
-include_lib("eunit/include/eunit.hrl").

add_test() -> ?assertEqual(3, yt_calc:add(1, 2)).

mul_test() -> ?assertEqual(6, yt_calc:mul(2, 3)).
