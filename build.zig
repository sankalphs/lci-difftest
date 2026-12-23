const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});
    const mod = b.createModule(.{ .root_source_file = b.path("src/main.zig"), .target = target, .optimize = optimize });
    const exe = b.addExecutable(.{ .name = "tally", .root_module = mod });
    b.installArtifact(exe);
    const tmod = b.createModule(.{ .root_source_file = b.path("src/tally.zig"), .target = target, .optimize = optimize });
    const t = b.addTest(.{ .root_module = tmod });
    const run = b.addRunArtifact(t);
    b.step("test", "Run unit tests").dependOn(&run.step);
}
