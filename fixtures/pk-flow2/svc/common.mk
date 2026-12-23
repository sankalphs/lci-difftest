.PHONY: test lint all
all: lint test
lint: ; @sh ../lint.sh $(NAME)
test: ; @sh test/run.sh
