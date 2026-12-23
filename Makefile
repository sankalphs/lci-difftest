all:
	@for i in 1 2 3 4 5 6; do echo "cc -c f$$i.c"; echo "f$$i.c:3:1: warning: unused" >&2; done
