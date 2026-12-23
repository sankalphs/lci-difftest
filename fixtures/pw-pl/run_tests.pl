:- initialization(main, main).
:- use_module(library(plunit)).
main :-
    set_test_options([output(always), format(log)]),
    load_files('test/sched.plt'),
    ( run_tests -> true ; halt(1) ).
