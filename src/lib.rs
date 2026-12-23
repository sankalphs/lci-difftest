/// is_multiple_of is stable since Rust 1.87: the MSRV leg must fail.
pub fn even(n: u32) -> bool {
    n.is_multiple_of(2)
}
#[test]
fn t() {
    assert!(even(4));
}
