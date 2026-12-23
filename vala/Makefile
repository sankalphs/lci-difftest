VALAC = valac $(VALAFLAGS) --pkg=posix --pkg=lim -X -Isrc -X -w -X -DGETTEXT_PACKAGE='"bin"'
all: out/bin out/test
out/res.c: src/app.gresource.xml src/banner.txt | out
	glib-compile-resources --sourcedir=src --generate-source --target=$@ $<
out/bin: src/shelf.vala src/main.vala out/res.c
	$(VALAC) --pkg=gio-2.0 --gresources=src/app.gresource.xml -d out -o bin src/shelf.vala src/main.vala out/res.c
out/test: src/shelf.vala tests/test_shelf.vala
	$(VALAC) -d out -o test src/shelf.vala tests/test_shelf.vala
out:
	mkdir -p out
check: out/test
	cd out && ./test --tap | tee tap.txt; ! grep '^not ok' tap.txt; test "$$(grep -c '^ok' tap.txt)" = 3
.PHONY: all check
