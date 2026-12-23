CC ?= gcc
CFLAGS ?= -O1 -g
CFLAGS += -Wall -Wextra -Werror -Iinclude
SUBDIRS := src tests
export CC CFLAGS SAN
.PHONY: all check clean install $(SUBDIRS)
all: src
src:
	$(MAKE) -C src
tests: src
	$(MAKE) -C tests
check: tests
	$(MAKE) -C tests check
install: all
	install -d $(DESTDIR)$(PREFIX)/lib $(DESTDIR)$(PREFIX)/include $(DESTDIR)$(PREFIX)/bin
	install -m 755 src/libring.so.1.2.0 $(DESTDIR)$(PREFIX)/lib/
	ln -sf libring.so.1.2.0 $(DESTDIR)$(PREFIX)/lib/libring.so.1
	ln -sf libring.so.1 $(DESTDIR)$(PREFIX)/lib/libring.so
	install -m 644 include/ring.h $(DESTDIR)$(PREFIX)/include/
	install -m 755 tools/ring-config.sh $(DESTDIR)$(PREFIX)/bin/ring-config
clean:
	$(MAKE) -C src clean
	$(MAKE) -C tests clean
