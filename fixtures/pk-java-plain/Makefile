.ONESHELL:
.DELETE_ON_ERROR:
SHELL := bash
.SHELLFLAGS := -euo pipefail -c
OUT ?= out
JAVAC := $(if $(JAVA_HOME),$(JAVA_HOME)/bin/)javac
SRC := $(shell find src -name '*.java')
$(OUT)/.compiled: $(SRC)
	mkdir -p $(OUT)
	printf '%s\n' $^ > $(OUT)/sources.txt
	$(JAVAC) $(JAVACFLAGS) -d $(OUT)/mods --module-source-path 'src/*/main' -m app,geo
	touch $@
jar: $(OUT)/.compiled
	mkdir -p $(OUT)/lib
	jar --create --file $(OUT)/lib/geo.jar --module-version $${VERSION:?} -C $(OUT)/mods/geo .
	jar --create --file $(OUT)/lib/app.jar --main-class app.Main --module-version $$VERSION -C $(OUT)/mods/app .
test: $(OUT)/.compiled
	$(JAVAC) -d $(OUT)/test --patch-module geo=test --module-path $(OUT)/mods $$(find test -name '*.java') -d $(OUT)/patch
	cp test/res/* $(OUT)/patch/
	java $(JFLAGS) --module-path $(OUT)/mods --patch-module geo=$(OUT)/patch --add-modules geo -m geo/geo.shape.ShapeTest $(GROUP) | tee $(OUT)/test.log
.PHONY: jar test
