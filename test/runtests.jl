push!(LOAD_PATH, joinpath(@__DIR__, "..", "src"))
using Test, Random, Stats
seed = parse(Int, get(ENV, "SEED", "1")); println("DIFF::seed=", seed)
@testset "all" begin
    @testset "med" begin
        rng = MersenneTwister(seed)
        for _ in 1:3
            xs = rand(rng, 1:9, 4); m = Stats.med(xs)
            @test count(<=(m), xs) >= 2
        end
        @test Stats.med([1, 2, 3, 4]) == 2.5
    end
    @testset "slug" begin
        @test Stats.slug("Größe X") == "gr-e-x"
    end
end
