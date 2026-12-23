#pragma once
#include <optional>
#include <string>
#include <string_view>
#include <vector>
#ifdef KV_HASH
#include <unordered_map>
#else
#include <map>
#endif

namespace kv {
class Store {
public:
  void set(std::string key, std::string value);
  std::optional<std::string> get(const std::string &key) const;
  std::vector<std::string> keys() const;
  std::string dump(char sep = '\n') const;

private:
#ifdef KV_HASH
  std::unordered_map<std::string, std::string> data_;
#else
  std::map<std::string, std::string> data_;
#endif
};
std::string upper(std::string_view s);
} // namespace kv
