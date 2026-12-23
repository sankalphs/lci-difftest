CC?=gcc
CFLAGS=-Wall -Wextra -g
all: build/app
build/app: src/main.c
	mkdir -p build
	$(CC) $(CFLAGS) $(EXTRA) -o $@ $<
test: build/app
	./build/app 3
crash: build/app
	./build/app
clean:
	rm -rf build
.PHONY: all test crash clean
