proptest::proptest! {
    #[test]
    fn small(a in 0u32..2000, b in 0u32..2000) {
        proptest::prop_assert!(snapr::total(a, b) < 1_000_000);
    }
}
