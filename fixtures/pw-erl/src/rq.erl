-module(rq).
-export([new/0, push/2, pop/1, size/1, stamp/1, render/1]).

new() -> {[], []}.

push(X, {In, Out}) -> {[X | In], Out}.

%% BUG: forgets to reverse the in-list, so three items come out in the wrong order
pop({[], []}) -> empty;
pop({In, []}) -> pop({[], In});
pop({In, [H | T]}) -> {H, {In, T}}.

size({In, Out}) -> length(In) + length(Out).

stamp(Secs) ->
    calendar:system_time_to_rfc3339(Secs, [{offset, ""}]).

render(Items) ->
    Unused = length(Items),
    [io_lib:format("~ts~n", [I]) || I <- Items].
