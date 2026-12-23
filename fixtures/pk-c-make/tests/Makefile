T := basic wrap overflow
BIN := $(T:%=test_%)
all: $(BIN)
test_%: test_%.c check.h ../src/libring.so.1.2.0
	$(CC) $(CFLAGS) -I../include $(SAN) -o $@ $< -L../src -lring -Wl,-rpath,'$$ORIGIN/../src'
check: $(BIN)
	@fail=0; for t in $(BIN); do ./$$t; rc=$$?; echo "$$t rc=$$rc"; [ $$rc -eq 0 ] || fail=1; done; exit $$fail
clean:
	rm -f $(BIN)
