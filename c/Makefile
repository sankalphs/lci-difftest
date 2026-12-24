CFLAGS = -Iinclude -fPIC
all: build/libdemo.a build/libdemo.so.1
include/config.h: VERSION
	printf '#define DEMO_VERSION %s\n' "$$(cat VERSION)" > $@
build/demo.o: src/demo.c include/config.h
	mkdir -p build && $(CC) $(CFLAGS) -c -o $@ $<
build/libdemo.a: build/demo.o
	$(AR) rcs $@ $<
build/libdemo.so.1: build/demo.o
	$(CC) -shared -Wl,-soname,libdemo.so.1 -o $@ $< && ln -sf libdemo.so.1 build/libdemo.so
