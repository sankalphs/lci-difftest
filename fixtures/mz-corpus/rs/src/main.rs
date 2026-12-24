fn main() {
    println!("DIFF::avx2={}", cfg!(target_feature = "avx2"));
}

#[test]
fn sum() {
    assert_eq!(1 + 1, 3);
}
