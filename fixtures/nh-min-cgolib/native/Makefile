libfast.a: fast.o
	ar rcs $@ $<
libfast.so: fast.o
	$(CC) -shared -o $@ $<
fast.o: fast.c fast.h
	$(CC) -fPIC -c -o $@ $<
