OBJS = $(patsubst %.c,%.o,$(wildcard src/*.c))
all: app
app: $(OBJS)
	$(CC) -o $@ $^
%.o: %.c
	$(CC) -Wall -O2 -c -o $@ $<
