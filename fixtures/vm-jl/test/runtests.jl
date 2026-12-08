using VmPkg
using Test

@testset "VmPkg" begin
    @test VmPkg.add(1, 2) == 3
    # planted bug: wrong expectation
    @test VmPkg.add(2, 2) == 5
end
