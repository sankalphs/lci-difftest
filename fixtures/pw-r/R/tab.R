arrange <- function(d, by) d[order(d[[by]]), , drop = FALSE]

read_rates <- function() {
  f <- system.file("extdata", "rates.csv", package = "tidyish")
  if (!nzchar(f)) stop("rates.csv is not in the package")
  read.csv(f)
}

as_day <- function(secs) format(as.POSIXct(secs, origin = "1970-01-01"), "%Y-%m-%d")
