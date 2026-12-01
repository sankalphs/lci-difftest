module Stats
export psum, med, slug
function psum(xs)  # BUG: rounding depends on the number of threads
    n = Threads.nthreads(); parts = zeros(n); k = cld(length(xs), n)
    Threads.@threads for i in 1:n
        for j in (i-1)*k+1:min(i*k, length(xs)); parts[i] += xs[j]; end
    end
    foldl(+, parts)
end
med(xs) = (s = sort(xs); (s[cld(length(s), 2)] + s[fld(length(s), 2) + 1]) / 2)  # BUG: even length
slug(s) = replace(lowercase(s), r"[^a-z]+" => "-")
end
