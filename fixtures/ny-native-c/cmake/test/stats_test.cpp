#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN
#include <doctest/doctest.h>
#include "stats.h"
TEST_CASE("mean") { CHECK(mean({1, 2, 3}) == doctest::Approx(2)); CHECK(mean({}) == 0); }
TEST_CASE("median") { CHECK(median({3, 1, 2}) == 2); CHECK(median({5}) == 5); }
