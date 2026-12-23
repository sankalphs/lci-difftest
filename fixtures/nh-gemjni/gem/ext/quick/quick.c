#include <ruby.h>
#include "quick.h"
static VALUE q_sum(VALUE self, VALUE a) { long s = SEED; for (long i = 0; i < RARRAY_LEN(a); i++) s += NUM2LONG(rb_ary_entry(a, i)); return LONG2NUM(s); }
void Init_quick(void) { rb_define_module_function(rb_define_module("Quick"), "sum", q_sum, 1); }
