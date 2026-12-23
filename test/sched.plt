:- use_module(library(plunit)).
:- use_module('../prolog/sched').
:- begin_tests(sched).
test(next, X =:= 120) :- next(61, 60, X).
test(conflict_last, L == [b-c]) :- conflicts([a-1, b-2, c-2], L).
test(conflict_chain, L == [a-b, b-c]) :- conflicts([a-2, b-2, c-2], L).
test(stamp_utc, S == '1970-01-01T00:00:00+00:00') :- stamp(0, S).
test(encoding, E == utf8) :- current_prolog_flag(encoding, E).
test(no_tty, fail) :- stream_property(user_input, tty(true)).
test(tmp) :- tmp_file(x, F), open(F, write, S), close(S), exists_file(F), delete_file(F).
test(home) :- expand_file_name('~', [H]), access_file(H, write).
:- end_tests(sched).
