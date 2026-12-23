JAVA_INC = $(JAVA_HOME)/include
out/libnhjni.so: c/native.c out/nh_Native.h
	$(CC) $(CFLAGS) -fwrapv -shared -fPIC -Iout -I$(JAVA_INC) -I$(JAVA_INC)/linux -o $@ $<
out/nh_Native.h: src/nh/Native.java
	javac -h out -d out $<
