require "mkmf"
abort "no strlen" unless have_func("strlen", "string.h")
create_makefile("quick/quick")
