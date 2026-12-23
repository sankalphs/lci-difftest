.tests <- list()
test <- function(name, expr) {
  r <- tryCatch({ force(expr); "ok" }, error = function(e) conditionMessage(e))
  .tests[[name]] <<- r
}
eq <- function(a, b) if (!identical(a, b)) stop(sprintf("%s != %s", deparse(a), deparse(b)))
library(tidyish)
d <- data.frame(k = c("b", "A", "a", "B"))
test("collation is case aware", eq(arrange(d, "k")$k, c("a", "A", "b", "B")))
test("rates are in the package", eq(nrow(read_rates()), 2L))
test("day is utc", eq(as_day(1704067200), "2024-01-01"))
test("not interactive", eq(interactive(), FALSE))
test("cores", eq(is.numeric(parallel::detectCores()), TRUE))
dir.create("reports", FALSE)
bad <- sum(.tests != "ok")
cat(sprintf('<testsuite tests="%d" failures="%d">', length(.tests), bad),
    sprintf('  <testcase name="%s">%s</testcase>', names(.tests), ifelse(.tests == "ok", "", "<failure/>")),
    "</testsuite>", file = "reports/junit.xml", sep = "\n")
for (n in names(.tests)) cat(n, ":", .tests[[n]], "\n")
if (bad) quit(status = bad)
