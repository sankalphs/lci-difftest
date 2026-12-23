:- module(sched, [next/3, slots/3, conflicts/2, stamp/2]).
:- use_module(library(lists)).

%!  next(+Now, +Period, -Next) the next run after Now
next(Now, P, Next) :- Next is ((Now // P) + 1) * P.

slots(From, To, _) :- From > To, !, fail.
slots(From, To, L) :- numlist(From, To, L).

% BUG: singleton variable, and it never sees a conflict of the last pair
conflicts([], []).
conflicts([A-S, B-S|T], [A-B|R]) :- !, conflicts(T, R).
conflicts([X|T], R) :- conflicts(T, R).

stamp(T, S) :- format_time(atom(S), '%FT%T%:z', T).
