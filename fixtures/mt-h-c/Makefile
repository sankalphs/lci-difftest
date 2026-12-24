app: obj/main.o obj/n.o
	cc -o $@ $^
obj/%.o: src/%.c src/n.h
	@mkdir -p obj
	cc -Wall -Werror -c -o $@ $<
