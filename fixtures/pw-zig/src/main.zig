const std = @import("std");
const tally = @import("tally.zig");

pub fn main() !void {
    var args = std.process.args();
    _ = args.next();
    const cmd = args.next() orelse {
        std.debug.print("usage: tally words|sum TEXT\n", .{});
        std.process.exit(64);
    };
    const text = args.next() orelse "";
    const out = std.io.getStdOut().writer();
    if (std.mem.eql(u8, cmd, "words"))   try out.print("{d}\n", .{tally.words(text)});
    if (std.mem.eql(u8, cmd, "sum")) try out.print("{d}\n", .{tally.checksum(text)});
    if (std.mem.eql(u8, cmd, "home")) try out.print("{s}\n", .{std.posix.getenv("HOME") orelse "none"});
}
