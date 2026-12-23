NASM = nasm -f elf64 -g -Isrc/ -Idata/ -w+all
all: out/check out/tiny
out/%.o: src/%.asm | out
	$(NASM) -o $@ $<
out/check: test/check.c out/lib.o
	gcc -Wall -Werror -no-pie -z noexecstack -o $@ $^
out/tiny: out/tiny.o out/lib.o
	ld -o $@ $^
out:
	mkdir -p out
clean:
	rm -rf out
.PHONY: all clean
