#[test]
fn a() {
    insta::assert_snapshot!(snapr::total(3, 4));
}
