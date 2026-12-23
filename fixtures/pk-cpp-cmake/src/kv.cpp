#include "kv/kv.hpp"
#include <algorithm>
#include <cctype>

namespace kv {
void Store::set(std::string key, std::string value) {
  data_[std::move(key)] = std::move(value);
}

std::optional<std::string> Store::get(const std::string &key) const {
  auto it = data_.find(key);
  if (it == data_.end())
    return std::nullopt;
  return it->second;
}

std::vector<std::string> Store::keys() const {
  std::vector<std::string> out;
  for (const auto &kv : data_)
    out.push_back(kv.first);
  return out;
}

std::string Store::dump(char sep) const {
  std::string out;
  for (const auto &[k, v] : data_)
    out += k + "=" + v + sep;
  return out;
}

std::string upper(std::string_view s) {
  std::string out(s);
  int count; // planted: unused variable, an error only with KV_WERROR
  std::transform(out.begin(), out.end(), out.begin(),
                 [](unsigned char c) { return std::toupper(c); });
  return out;
}
} // namespace kv
