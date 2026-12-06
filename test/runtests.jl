using Calc
using Test

@testset "calc" begin
    @test add(2, 3) == 5
    @test mul(2, 3) == 6
    if get(ENV, "PLANT", "") == "1"
        @test add(2, 2) == 5  # planted failure
    end
end
