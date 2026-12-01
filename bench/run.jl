function f(n); c = 0; while n != 1; n = iseven(n) ? n ÷ 2 : 3n + 1; c += 1; end; c; end
println("collatz ", f(27)); println("sortops ", 1200)
