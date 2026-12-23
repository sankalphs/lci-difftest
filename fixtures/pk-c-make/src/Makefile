libring.so.1.2.0: ring.c ../include/ring.h
	$(CC) $(CFLAGS) -I../include $(SAN) -fPIC -shared -Wl,-soname,libring.so.1 -o $@ $<
	ln -sf $@ libring.so.1
	ln -sf libring.so.1 libring.so
clean:
	rm -f libring.so* *.o *.gc*
