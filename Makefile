OBJ = main.o a.o b.o c.o
app: $(OBJ)
	$(CC) -o $@ $(OBJ)
%.o: %.c lib.h
	$(CC) -O2 -c -o $@ $<
test: app
	./app | grep -qx "total 6"
clean:
	rm -f app $(OBJ)
