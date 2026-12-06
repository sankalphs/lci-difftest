CC ?= gcc
CFLAGS = -std=c11 -O0 -g -Wall
OUT = build

.PHONY: all test werror crash asan clean

all: $(OUT)/app

$(OUT):
	mkdir -p $(OUT)

$(OUT)/app: src/main.c src/calc.c | $(OUT)
	$(CC) $(CFLAGS) -o $@ $^

$(OUT)/test_calc: src/test_calc.c src/calc.c | $(OUT)
	$(CC) $(CFLAGS) -o $@ $^

test: $(OUT)/test_calc
	./$(OUT)/test_calc

werror: | $(OUT)
	$(CC) $(CFLAGS) -Werror -o $(OUT)/warn src/warn.c

crash: | $(OUT)
	$(CC) $(CFLAGS) -o $(OUT)/segv src/segv.c

asan: | $(OUT)
	$(CC) $(CFLAGS) -fsanitize=address -fno-omit-frame-pointer -o $(OUT)/overflow src/overflow.c

clean:
	rm -rf $(OUT)
