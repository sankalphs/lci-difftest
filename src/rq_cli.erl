-module(rq_cli).
-export([main/1]).

main(["count" | Items]) ->
    Q = lists:foldl(fun rq:push/2, rq:new(), Items),
    io:format("~p~n", [rq:size(Q)]);
main(["version"]) ->
    io:format("~s~n", [os:getenv("RQ_VERSION", "dev")]);
main(_) ->
    io:format(standard_error, "usage: rq count ITEM...~n", []),
    halt(64).
