#include <node_api.h>
static napi_value F(napi_env e, napi_callback_info i) { napi_value v; napi_create_int32(e, 44, &v); return v; }
NAPI_MODULE_INIT() { napi_value f; napi_create_function(env, 0, 0, F, 0, &f); napi_set_named_property(env, exports, "f", f); return exports; }
