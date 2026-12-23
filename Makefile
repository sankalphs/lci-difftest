VERSION ?= $(shell git describe --tags --always --dirty 2>/dev/null)
PREFIX ?= /usr
CFLAGS ?= -O2 -g
OBJS = build/greet.o build/main.o

all: build/greet build/libgreet.so
build/%.o: src/%.c src/greet.h | build
	$(CC) $(CFLAGS) -fPIC -DVERSION='"$(VERSION)"' -c -o $@ $<
build/libgreet.so: build/greet.o
	$(CC) -shared -Wl,-soname,libgreet.so.1 -o build/libgreet.so.1 $< && ln -sf libgreet.so.1 $@
build/greet: build/main.o build/libgreet.so
	$(CC) -o $@ build/main.o -Lbuild -lgreet
build:
	mkdir -p build
install: all
	install -Dm755 build/greet $(DESTDIR)$(PREFIX)/bin/greet
	install -Dm644 build/libgreet.so.1 $(DESTDIR)$(PREFIX)/lib/libgreet.so.1
	ln -sf libgreet.so.1 $(DESTDIR)$(PREFIX)/lib/libgreet.so
	install -Dm644 src/greet.h $(DESTDIR)$(PREFIX)/include/greet.h
