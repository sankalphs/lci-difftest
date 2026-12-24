build/app: main.c
	mkdir -p build
	cc -o $@ main.c
