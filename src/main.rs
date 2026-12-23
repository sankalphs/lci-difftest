fn main() {
    println!("DIFF::app={}", 1);
}
#[test]
fn t() {
    // planted bug: needs AVX2 code that the build does not enable
    assert!(cfg!(target_feature = "avx2"));
}
