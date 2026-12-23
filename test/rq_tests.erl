-module(rq_tests).
-include_lib("eunit/include/eunit.hrl").

fifo_test() ->
    Q = lists:foldl(fun rq:push/2, rq:new(), [a, b, c]),
    {A, _} = rq:pop(Q),
    ?assertEqual(a, A).

size_test() -> ?assertEqual(2, rq:size(rq:push(1, rq:push(2, rq:new())))).

local_offset_test() ->
    ?assertEqual("1970-01-01T00:00:00+00:00", rq:stamp(0)).

encoding_test() ->
    ?assertEqual(utf8, file:native_name_encoding()).

schedulers_test() ->
    ?assert(erlang:system_info(schedulers_online) >= 1).
