const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});
    const t = b.addTest(.{
        .root_source_file = b.path("src/main.zig"),
        .target = target,
        .optimize = optimize,
    });
    const run = b.addRunArtifact(t);
    const step = b.step("test", "Run unit tests");
    step.dependOn(&run.step);

    const bad = b.addTest(.{
        .root_source_file = b.path("bad/fail.zig"),
        .target = target,
        .optimize = optimize,
    });
    const run_bad = b.addRunArtifact(bad);
    const bad_step = b.step("test-bad", "Run the planted failing test");
    bad_step.dependOn(&run_bad.step);
}
