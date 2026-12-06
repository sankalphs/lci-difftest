CC ?= gcc
CFLAGS ?= -Wall -O0

all: mathtest ok

ok: ok.c
	$(CC) $(CFLAGS) -o $@ $<

mathtest: mathtest.c mathlib.c mathlib.h
	$(CC) $(CFLAGS) -o $@ mathtest.c mathlib.c

test: mathtest
	./mathtest

bad: bad.c
	$(CC) $(CFLAGS) -o $@ $<

.PHONY: all test
