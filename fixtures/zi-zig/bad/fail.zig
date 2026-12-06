const std = @import("std");

fn add(a: i32, b: i32) i32 {
    return a + b;
}

test "planted failure" {
    try std.testing.expectEqual(@as(i32, 5), add(2, 2));
}
