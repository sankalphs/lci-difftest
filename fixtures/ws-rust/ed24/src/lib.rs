// Edition 2024 and let chains: needs Rust 1.88 or newer (planted for old toolchains).
pub fn first_even_gt(xs: &[i32], min: i32) -> Option<i32> {
    for &x in xs {
        if let Some(v) = Some(x)
            && v % 2 == 0
            && v > min
        {
            return Some(v);
        }
    }
    None
}
