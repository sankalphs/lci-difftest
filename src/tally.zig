const std = @import("std");

/// Counts words.
/// BUG: a run of two spaces counts as a word
pub fn words(s: []const u8) usize {
    if (s.len == 0) return 0;
    var n: usize = 1;
    for (s) |c| {
        if (c == ' ') n += 1;
    }
    return n;
}

/// BUG: the sum overflows for u8 (a panic in Debug, wraps in ReleaseFast)
pub fn checksum(s: []const u8) u8 {
    var sum: u8 = 0;
    for (s) |c| sum += c;
    return sum;
}

test "words" {
    try std.testing.expectEqual(@as(usize, 2), words("a b"));
}

test "double space" {
    try std.testing.expectEqual(@as(usize, 2), words("a  b"));
}
