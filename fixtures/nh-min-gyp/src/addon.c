#include <node_api.h>
static napi_value Add(napi_env env, napi_callback_info info) {
  size_t argc = 2; napi_value argv[2], r; double a, b;
  napi_get_cb_info(env, info, &argc, argv, NULL, NULL);
  napi_get_value_double(env, argv[0], &a);
  napi_get_value_double(env, argv[1], &b);
  napi_create_double(env, a + b, &r);
  return r;
}
NAPI_MODULE_INIT() {
  napi_value f;
  napi_create_function(env, "add", NAPI_AUTO_LENGTH, Add, NULL, &f);
  napi_set_named_property(env, exports, "add", f);
  return exports;
}
