-module(maybe_mod).
-export([f/1]).

%% The maybe expression is on by default only from OTP 27: a compile error on OTP 26.
f(X) ->
    maybe
        {ok, Y} ?= X,
        Y
    else
        _ -> error
    end.
