CFLAGS = -O0 --coverage

t: t.o shop.o
	$(CC) --coverage -o $@ t.o shop.o

test: t
	./t
