-include config.mk
CFLAGS += -Wall -Wextra
all: tool
tool: tool.c
	$(CC) $(CFLAGS) -o $@ $<
check: tool
	@./tool 2 | grep -q 4 && echo "DIFF::chk=ok"
	./tool 3 | grep -q 6
lint:
	@grep -n 'TODO' tool.c && echo "tool.c:3: error: TODO left" && exit 2
distcheck: tool
	@test -f missing.txt || { echo "missing.txt not in dist" >&2; false; }
.PHONY: all check lint distcheck
