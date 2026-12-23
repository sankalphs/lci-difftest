#include <node_api.h>
static napi_value Hash(napi_env env, napi_callback_info info) {
  size_t argc = 1; napi_value argv[1], r; char b[64]; size_t n; unsigned h = 5381;
  napi_get_cb_info(env, info, &argc, argv, nullptr, nullptr);
  napi_get_value_string_utf8(env, argv[0], b, sizeof b, &n);
  for (size_t i = 0; i < n; i++) h = h * 33 + (unsigned char)b[i];
  napi_create_uint32(env, h, &r);
  return r;
}
NAPI_MODULE_INIT() {
  napi_value f;
  napi_create_function(env, "hash", NAPI_AUTO_LENGTH, Hash, nullptr, &f);
  napi_set_named_property(env, exports, "hash", f);
  return exports;
}
