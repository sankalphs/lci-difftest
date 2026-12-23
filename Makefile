WERROR ?= 1
CFLAGS += -Wall $(if $(filter 1,$(WERROR)),-Werror)

version:
	@echo 1.2.3

app: app.c
	$(CC) $(CFLAGS) -o $@ $<

ci:
	lci run --json --no-cache --isolate
