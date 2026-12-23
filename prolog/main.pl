:- use_module(sched).
:- initialization(main, main).
main([Now, P]) :- !, atom_number(Now, N), atom_number(P, Q), next(N, Q, X), format("~w~n", [X]).
main(_) :- format(user_error, "usage: sched NOW PERIOD~n", []), halt(64).
