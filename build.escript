#!/usr/bin/env escript
main([Out]) ->
    Files = [begin {ok, B} = file:read_file(F), {filename:basename(F), B} end || F <- filelib:wildcard("ebin/rq*.beam"), string:find(F, "tests") =:= nomatch],
    ok = escript:create(Out, [shebang, {comment, "rq"}, {emu_args, "-escript main rq_cli"}, {archive, Files, []}]),
    ok = file:change_mode(Out, 8#755).
