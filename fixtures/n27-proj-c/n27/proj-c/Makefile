SAN ?= none
F = $(if $(filter none,$(SAN)),,-fsanitize=$(SAN) -fno-sanitize-recover=all)
t: t.c
	$(CC) -O0 -g $(F) -o $@ $<
