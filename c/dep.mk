here := $(CURDIR)
all: ; @test -f "$(here)/ok.c" && echo "DIFF::curdir=ok"
