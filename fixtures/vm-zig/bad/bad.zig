const std = @import("std");

test "planted" {
    // planted bug
    try std.testing.expectEqual(@as(i32, 5), 2 + 2);
}
